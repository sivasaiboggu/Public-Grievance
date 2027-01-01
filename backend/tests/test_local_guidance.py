from sqlalchemy import select

from app.ml.topics import suggest
from app.models import Complaint, MLFeedback, MLPrediction, Role, User
from app.suggestions import get_admin_suggestions_summary


def test_multiple_issues():
    for description in [
        "potholes and garbage",
        "गड्ढे और कचरा",
        "గుంతలు మరియు చెత్త",
        "சாலையில் பள்ளம் மற்றும் குப்பை",
        "ಗುಂಡಿ ಮತ್ತು ಕಸ",
        "റോഡിൽ കുഴി, മാലിന്യം",
    ]:
        assert suggest(description) == ["garbage", "road_damage"]
    assert suggest("మ్యాన్‌హోల్") == ["open_drain"]
    assert suggest("தெரு விளக்கு, குடிநீர்") == ["street_light", "water_supply"]


def test_admin_counts_only_local_reports(account, db_factory):
    account(Role.ADMIN, jurisdiction="north")
    account(Role.CITIZEN, jurisdiction="north")
    account(Role.CITIZEN, jurisdiction="south")
    with db_factory() as db:
        admin = db.scalar(select(User).where(User.role == Role.ADMIN))
        for citizen in db.scalars(select(User).where(User.role == Role.CITIZEN)):
            area = citizen.jurisdiction_id
            report = Complaint(
                tracking_id=f"GG-{area}",
                citizen_id=citizen.id,
                client_request_id=area,
                request_hash="a" * 64,
                jurisdiction_id=area,
                title="Test report",
                description="Test",
                category="garbage",
                latitude=10,
                longitude=76,
                location_text="Test",
            )
            db.add(report)
            db.flush()
            prediction = MLPrediction(
                kind="photo_check",
                report_id=report.id,
                model_name="test",
                model_version="fixture",
                output_json="{}",
            )
            db.add(prediction)
            db.flush()
            db.add(
                MLFeedback(
                    prediction_id=prediction.id,
                    user_id=citizen.id,
                    feedback_choice="right" if area == "north" else "wrong",
                )
            )
        db.flush()
        result = get_admin_suggestions_summary(admin, db)
        assert result["stats_30_days"] == {
            "suggestions_made": 1,
            "looks_right_count": 1,
            "not_right_count": 0,
        }
        assert result["feature_stats"]["photo_check"] == {
            "shown": 1,
            "agreed": 1,
            "not_right": 0,
        }
