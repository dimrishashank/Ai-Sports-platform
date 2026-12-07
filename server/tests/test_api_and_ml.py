"""
Automated tests for AI Sports Platform backend API, MongoDB fault tolerance,
biomechanical geometry, and leak-free ML form classification & rep calibration.
"""
import os
import sys
import re
import tempfile
import unittest
from unittest.mock import patch

from bson import ObjectId

SERVER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

import db as db_module
from app import create_app
from ai_training import classifier, trainer
from services.video_analysis import _get_joint_config, calculate_angle


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeUpdateResult:
    def __init__(self, matched_count, modified_count=0):
        self.matched_count = matched_count
        self.modified_count = modified_count


class FakeDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, field, direction=-1):
        self._docs.sort(key=lambda d: str(d.get(field, "")), reverse=(direction < 0))
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


def _match_doc(doc, query):
    if not query:
        return True
    for k, cond in query.items():
        if k == "$or":
            if not any(_match_doc(doc, sub) for sub in cond):
                return False
            continue
        val = doc.get(k)
        if isinstance(cond, dict):
            if "$regex" in cond:
                flags = re.IGNORECASE if "i" in cond.get("$options", "") else 0
                if not re.search(cond["$regex"], str(val or ""), flags):
                    return False
            if "$in" in cond and val not in cond["$in"]:
                return False
            if "$ne" in cond and val == cond["$ne"]:
                return False
            if "$exists" in cond:
                exists = k in doc
                if exists != bool(cond["$exists"]):
                    return False
        else:
            if val != cond:
                return False
    return True


class FakeCollection:
    def __init__(self):
        self._docs = []

    def create_index(self, *args, **kwargs):
        return "ok"

    def find_one(self, query=None, projection=None):
        for doc in self._docs:
            if _match_doc(doc, query or {}):
                if projection and projection.get("_id") == 0:
                    return {k: v for k, v in doc.items() if k != "_id"}
                return dict(doc)
        return None

    def find(self, query=None, projection=None):
        matched = []
        for doc in self._docs:
            if _match_doc(doc, query or {}):
                if projection and projection.get("_id") == 0:
                    matched.append({k: v for k, v in doc.items() if k != "_id"})
                else:
                    matched.append(dict(doc))
        return FakeCursor(matched)

    def insert_one(self, doc):
        copy = dict(doc)
        if "_id" not in copy:
            copy["_id"] = ObjectId()
        self._docs.append(copy)
        return FakeInsertResult(copy["_id"])

    def update_one(self, query, update, upsert=False):
        for i, doc in enumerate(self._docs):
            if _match_doc(doc, query):
                if "$set" in update:
                    self._docs[i].update(update["$set"])
                return FakeUpdateResult(1, 1)
        if upsert and "$set" in update:
            new_doc = dict(query)
            new_doc.update(update["$set"])
            if "_id" not in new_doc:
                new_doc["_id"] = ObjectId()
            self._docs.append(new_doc)
            return FakeUpdateResult(1, 1)
        return FakeUpdateResult(0, 0)

    def delete_one(self, query):
        for i, doc in enumerate(self._docs):
            if _match_doc(doc, query):
                del self._docs[i]
                return FakeDeleteResult(1)
        return FakeDeleteResult(0)

    def count_documents(self, query=None):
        return sum(1 for doc in self._docs if _match_doc(doc, query or {}))

    def distinct(self, field):
        return list({doc.get(field) for doc in self._docs if field in doc})

    def aggregate(self, pipeline):
        return []


class FakeDB:
    def __init__(self):
        self.users = FakeCollection()
        self.test_results = FakeCollection()
        self.submissions = FakeCollection()
        self.notifications = FakeCollection()
        self.support_messages = FakeCollection()
        self.exercise_patterns = FakeCollection()
        self.reference_patterns = FakeCollection()
        self.test_types = FakeCollection()
        self.demo_videos = FakeCollection()
        self.ai_training_data = FakeCollection()


class TestBackendAPIAndML(unittest.TestCase):
    def tearDown(self):
        db_module.close_db()

    def test_tls_uri_detection_and_offline_resilience(self):
        self.assertFalse(db_module._uri_uses_tls("mongodb://localhost:27017/ai_sports"))
        self.assertTrue(db_module._uri_uses_tls("mongodb+srv://cluster0.example.mongodb.net/ai_sports"))
        self.assertTrue(db_module._uri_uses_tls("mongodb://host:27017/db?tls=true"))

        db_module.close_db()
        with patch("db.MongoClient", side_effect=RuntimeError("Simulated offline MongoDB")), patch("app.init_storage"):
            self.assertFalse(db_module.init_db())
            app = create_app()
            client = app.test_client()

            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.get_json()["database"], "unavailable")

            types_res = client.get("/api/tests/types")
            self.assertEqual(types_res.status_code, 200)
            self.assertGreaterEqual(len(types_res.get_json()["types"]), 3)

            demo_res = client.get("/api/videos/demo")
            self.assertEqual(demo_res.status_code, 200)
            self.assertEqual(demo_res.get_json()["demos"], {})

    def test_auth_submission_rbac_and_invalid_object_id(self):
        fake_db = FakeDB()
        db_module.set_db(fake_db)

        with patch("app.init_storage"):
            app = create_app()
        client = app.test_client()

        # 1. Register athlete & verify JWT token
        reg = client.post("/api/auth/register", json={
            "name": "Test Athlete",
            "email": "athlete@test.com",
            "password": "password123",
            "dob": "2006-05-01",
            "gender": "Male",
            "location": "Dehradun",
        })
        self.assertEqual(reg.status_code, 201)
        token = reg.get_json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Athlete cannot hit HeadAdmin training endpoint
        forbidden = client.get("/api/training/status", headers=headers)
        self.assertEqual(forbidden.status_code, 403)

        # 3. Invalid ObjectId returns clean 400 (not 500)
        bad_id = client.get("/api/tests/not-a-valid-object-id", headers=headers)
        self.assertEqual(bad_id.status_code, 400)
        self.assertEqual(bad_id.get_json()["error"], "Invalid identifier")

        # 4. Non-numeric score returns clean 400
        bad_score = client.post("/api/tests/submit", data={
            "test_type": "Pushups",
            "score": "abc",
            "duration": "60",
        }, headers=headers)
        self.assertEqual(bad_score.status_code, 400)

        # 5. Valid test submission returns benchmark percentile & rating
        sub = client.post("/api/tests/submit", data={
            "test_type": "Pushups",
            "score": "30",
            "duration": "60",
        }, headers=headers)
        self.assertEqual(sub.status_code, 201)
        payload = sub.get_json()["result"]
        self.assertEqual(payload["score"], 30.0)
        self.assertGreater(payload["percentile"], 0)
        self.assertTrue(payload["rating"])

    def test_biomechanical_helpers_and_leak_free_classifier(self):
        # Angle math verification
        self.assertAlmostEqual(calculate_angle((1, 0), (0, 0), (0, 1)), 90.0, places=4)
        self.assertAlmostEqual(calculate_angle((-1, 0), (0, 0), (1, 0)), 180.0, places=4)
        self.assertEqual(_get_joint_config("Vertical Jump")["up_threshold"], 160)

        # Synthetic rep sequence (~10-15 Hz sampling) with 2 clean UP -> DOWN -> UP cycles
        angles = (
            [165, 165, 162, 155]
            + [125, 100, 85, 100, 128]
            + [158, 165, 166, 162, 152]
            + [125, 95, 80, 105, 130]
            + [156, 165, 165, 165]
        )
        timestamps = [i * 0.1 for i in range(len(angles))]
        reps, rep_metrics, durations = trainer._count_reps_enhanced(angles, timestamps, 120, 140)
        self.assertEqual(reps, 2)
        self.assertEqual(len(rep_metrics), 2)
        self.assertEqual(len(durations), 2)

        # Train form classifier + rep calibrator in isolated temp dir
        fake_db = FakeDB()
        for i in range(6):
            fake_db.exercise_patterns.insert_one({
                "test_type": "Pushups",
                "label": "correct",
                "ai_rep_count": 10 + i,
                "expected_reps": 11 + i,
                "pattern": {
                    "angle_stats": {
                        "primary": {"min": 80 + i, "max": 170, "mean": 130, "std": 35, "range": 90, "median": 132, "iqr": 50},
                        "secondary": {"mean": 45, "std": 10},
                        "body_line": {"mean": 174, "std": 3},
                        "hip_sag": {"mean": 172, "std": 3},
                    },
                    "bilateral_symmetry": {"mean_diff": 2.0, "max_diff": 5.0},
                    "angular_velocity": {"mean": 55.0, "max": 110.0},
                    "angular_acceleration": {"mean": 180.0},
                    "quality_scores": {"smoothness": 0.6, "shoulder_stability": 0.01, "cadence_regularity": 0.1, "bilateral_score": 0.93},
                    "visibility": {"mean": 0.95, "min": 0.85},
                    "rep_duration_stats": {"mean": 1.8, "std": 0.1, "min": 1.6, "max": 2.0},
                },
            })
            fake_db.exercise_patterns.insert_one({
                "test_type": "Pushups",
                "label": "foul",
                "ai_rep_count": 8 + i,
                "expected_reps": 9 + i,
                "pattern": {
                    "angle_stats": {
                        "primary": {"min": 122 + i, "max": 152, "mean": 140, "std": 12, "range": 30, "median": 141, "iqr": 16},
                        "secondary": {"mean": 30, "std": 5},
                        "body_line": {"mean": 135, "std": 14},
                        "hip_sag": {"mean": 132, "std": 15},
                    },
                    "bilateral_symmetry": {"mean_diff": 16.0, "max_diff": 30.0},
                    "angular_velocity": {"mean": 25.0, "max": 50.0},
                    "angular_acceleration": {"mean": 300.0},
                    "quality_scores": {"smoothness": 0.3, "shoulder_stability": 0.08, "cadence_regularity": 0.8, "bilateral_score": 0.5},
                    "visibility": {"mean": 0.72, "min": 0.55},
                    "rep_duration_stats": {"mean": 1.1, "std": 0.7, "min": 0.6, "max": 2.1},
                },
            })

        with tempfile.TemporaryDirectory() as tmp_models:
            with patch.object(classifier, "MODEL_DIR", tmp_models):
                res = classifier.train_form_classifier(fake_db, "Pushups")
                self.assertTrue(res["model_trained"])
                self.assertGreaterEqual(res["accuracy"], 0.9)

                rep_res = classifier.train_rep_calibrator(fake_db, "Pushups")
                self.assertTrue(rep_res["model_trained"])

                good_pred = classifier.predict_form(
                    fake_db.exercise_patterns.find_one({"label": "correct"}),
                    "Pushups",
                )
                self.assertTrue(good_pred["model_available"])
                self.assertEqual(good_pred["prediction"], "correct")

                calibrated = classifier.calibrate_reps(10, "Pushups")
                self.assertEqual(calibrated, 11)


if __name__ == "__main__":
    unittest.main()
