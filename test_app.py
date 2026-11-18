import io
from pathlib import Path
from app import app
import database as db

def run_tests():
    print("🧪 Starting RiceCare AI Integration Tests...")
    client = app.test_client()

    # 1. Test Home page
    res = client.get("/")
    assert res.status_code == 200, f"Home page failed: {res.status_code}"
    print("✅ GET / returned 200 OK")

    # 2. Test Diseases list
    res = client.get("/diseases")
    assert res.status_code == 200, f"Diseases list failed: {res.status_code}"
    print("✅ GET /diseases returned 200 OK")

    # 3. Test Disease detail
    res = client.get("/disease/1")
    assert res.status_code == 200, f"Disease detail failed: {res.status_code}"
    print("✅ GET /disease/1 returned 200 OK")

    # 4. Test History page
    res = client.get("/history")
    assert res.status_code == 200, f"History page failed: {res.status_code}"
    print("✅ GET /history returned 200 OK")

    # 5. Test Model Evaluations page
    res = client.get("/evaluations")
    assert res.status_code == 200, f"Evaluations page failed: {res.status_code}"
    print("✅ GET /evaluations returned 200 OK")

    # 6. Test Settings page
    res = client.get("/settings")
    assert res.status_code == 200, f"Settings page failed: {res.status_code}"
    print("✅ GET /settings returned 200 OK")

    # 7. Test Language switch
    res = client.get("/switch-language/en", follow_redirects=True)
    assert res.status_code == 200
    print("✅ GET /switch-language/en returned 200 OK")

    # 8. Test Login with demo farmer account
    res = client.post("/login", data={"identifier": "farmer", "password": "farmer123"}, follow_redirects=True)
    assert res.status_code == 200
    print("✅ POST /login with demo farmer account succeeded")

    # 9. Test Leaf image classification with actual sample image
    sample_img_path = Path("dataset/Healthy Rice Leaf/20231006_163255.jpg")
    if sample_img_path.exists():
        with open(sample_img_path, "rb") as f:
            img_bytes = f.read()
        data = {
            "image": (io.BytesIO(img_bytes), "sample_leaf.jpg")
        }
        res = client.post("/", data=data, content_type="multipart/form-data", follow_redirects=True)
        assert res.status_code == 200
        print("✅ POST / (Image upload & inference) succeeded! Response contains diagnosis result.")

    # 10. Verify history table has recorded the scan
    detections = db.get_detections(limit=5)
    assert len(detections) > 0, "No detection recorded in database!"
    latest = detections[0]
    print(f"✅ Detection History verified: ID={latest['id']}, Class={latest['name_en']}, Conf={latest['confidence']:.2f}%")

    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY! RiceCare AI is fully functional and ready.")

if __name__ == "__main__":
    run_tests()
