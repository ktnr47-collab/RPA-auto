import json
from pathlib import Path

from src.utils.content_loader import load_posts, save_posts


def test_load_csv(tmp_path: Path):
    csv_path = tmp_path / "posts.csv"
    csv_path.write_text(
        "id,platform,type,text,media_path,scheduled_at,status,error\n"
        "1,x,text,hello,,,pending,\n"
        '2,instagram,image,caption,"a.jpg,b.jpg",,pending,\n',
        encoding="utf-8",
    )

    records = load_posts(csv_path)

    assert len(records) == 2
    assert records[0].platform == "x"
    assert records[0].media_paths == []
    assert records[1].media_paths == ["a.jpg", "b.jpg"]


def test_load_json(tmp_path: Path):
    json_path = tmp_path / "posts.json"
    json_path.write_text(
        json.dumps(
            [
                {
                    "id": "1",
                    "platform": "tiktok",
                    "type": "video",
                    "text": "caption",
                    "media_path": "video.mp4",
                    "status": "pending",
                }
            ]
        ),
        encoding="utf-8",
    )

    records = load_posts(json_path)

    assert len(records) == 1
    assert records[0].platform == "tiktok"
    assert records[0].media_paths == ["video.mp4"]


def test_round_trip_csv(tmp_path: Path):
    csv_path = tmp_path / "posts.csv"
    csv_path.write_text(
        "id,platform,type,text,media_path,scheduled_at,status,error\n"
        "1,x,text,hello,,,pending,\n",
        encoding="utf-8",
    )

    records = load_posts(csv_path)
    records[0].status = "posted"
    save_posts(csv_path, records)

    reloaded = load_posts(csv_path)
    assert reloaded[0].status == "posted"
