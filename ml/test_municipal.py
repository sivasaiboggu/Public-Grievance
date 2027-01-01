from municipal_inventory import audit


def test_points_are_not_counted_twice():
    rows = [
        {"region": region, "latitude": lat, "longitude": "72"}
        for region, lat in [
            ("India", "20"),
            ("India", "20.0"),
            ("India", "NaN"),
            ("Nepal", "28"),
        ]
    ]
    assert audit(rows, "edk")["audit"] == {
        "rows": 4,
        "india": 3,
        "repeat_key": 1,
        "invalid_point": 1,
        "retained": 1,
    }


def test_topic_counts_are_nonexclusive():
    row = {
        "work_bill_id": "1",
        "date": "2024-04-03",
        "work_description": "road drain",
        "work_order_title": "road",
    }
    result = audit(
        [row, row, {**row, "date": "2049-04-12", "work_bill_id": "2"}], "bills"
    )
    assert result["topic_mentions"] == {"road": 1, "drainage": 1}
    assert result["audit"] == {
        "rows": 3,
        "retained": 1,
        "repeat_key": 1,
        "any_topic": 1,
        "invalid_date": 1,
    }
