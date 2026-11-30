"""Optional MySQL persistence for non-identifying analysis summaries."""

from __future__ import annotations

import json
import os


def save_analysis(report: dict) -> None:
    """Save score and skill summary; never persist resume text or contact details."""
    import mysql.connector

    required = ["MYSQL_HOST", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError("Set database configuration: " + ", ".join(missing))

    connection = mysql.connector.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
        connection_timeout=5,
    )
    try:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resume_analyses (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                created_at VARCHAR(40) NOT NULL,
                match_score TINYINT UNSIGNED NOT NULL,
                matched_skills JSON NOT NULL,
                missing_skills JSON NOT NULL,
                suggested_roles JSON NOT NULL
            )
        """)
        cursor.execute(
            "INSERT INTO resume_analyses (created_at, match_score, matched_skills, missing_skills, suggested_roles) VALUES (%s, %s, %s, %s, %s)",
            (
                report["created_at"], report["match_score"],
                json.dumps(report["matched_skills"]), json.dumps(report["missing_skills"]),
                json.dumps([role[0] for role in report["roles"]]),
            ),
        )
        connection.commit()
        cursor.close()
    finally:
        connection.close()
