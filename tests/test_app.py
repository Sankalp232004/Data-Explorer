import io


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_home_renders_and_sets_security_headers(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"


def test_upload_flow_profile_and_export(client):
    csv_bytes = b"date,region,sales,cost\n2025-01-01,North,100,60\n2025-01-02,South,150,80\n"
    upload = client.post(
        "/",
        data={"file": (io.BytesIO(csv_bytes), "quarterly.csv")},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert upload.status_code == 302
    location = upload.headers["Location"]
    assert location.startswith("/explore/upload/")
    dataset_id = location.rsplit("/", 1)[-1]

    page = client.get(location)
    assert page.status_code == 200
    assert b"Quality Score" in page.data

    chart = client.post(
        location,
        data={"chart_type": "bar", "x_axis": "region", "y_axis": "sales", "aggregation": "sum"},
    )
    assert chart.status_code == 200

    api = client.get(f"/api/profile/upload/{dataset_id}")
    assert api.status_code == 200
    payload = api.get_json()
    assert payload["profile"]["row_count"] == 2

    md = client.get(f"/export/upload/{dataset_id}/report.md")
    assert md.status_code == 200
    assert b"# Data Quality & Profiling Report" in md.data


def test_invalid_upload_and_missing_dataset_return_errors(client):
    bad = client.post(
        "/",
        data={"file": (io.BytesIO(b"not csv"), "malware.txt")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400
    assert client.get("/explore/upload/../../etc/passwd").status_code == 404
    assert client.get("/api/profile/sample/does-not-exist").status_code == 404
