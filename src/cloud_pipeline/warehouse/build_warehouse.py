"""Build the DuckDB analytical warehouse for the AMI cloud pipeline."""

import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import duckdb
from google.cloud import storage


LOG = logging.getLogger("ami_duckdb_warehouse")


def build_warehouse(
    input_dir: Path,
    warehouse_path: Path,
    bucket_name: str,
    output_prefix: str,
):
    """Build and upload the AMI DuckDB warehouse."""

    required_files = [
        "speaker_segments.csv",
        "speaker_stats.csv",
        "meeting_metadata.csv",
        "validation_issues.csv",
        "transformation_summary.json",
    ]

    for filename in required_files:
        path = input_dir / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Required pipeline output missing: {path}"
            )

    warehouse_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Start with a clean warehouse for this pipeline run.
    if warehouse_path.exists():
        warehouse_path.unlink()

    LOG.info(
        "Creating DuckDB warehouse at %s",
        warehouse_path,
    )

    con = duckdb.connect(str(warehouse_path))

    try:
        # -------------------------------------------------
        # FACT: speaker segments
        # -------------------------------------------------

        con.execute(
            """
            CREATE TABLE fact_speaker_segments AS
            SELECT
                row_number() OVER () AS segment_id,
                meeting_id,
                speaker AS speaker_id,
                CAST(start AS DOUBLE) AS start_time,
                CAST("end" AS DOUBLE) AS end_time,
                CAST(duration AS DOUBLE) AS duration_sec
            FROM read_csv_auto(?)
            """,
            [str(input_dir / "speaker_segments.csv")],
        )

        # -------------------------------------------------
        # DIMENSION: meetings
        # -------------------------------------------------

        con.execute(
            """
            CREATE TABLE dim_meetings AS
            SELECT
                meeting_id,
                CAST(num_annotation_files AS INTEGER)
                    AS num_annotation_files,
                CAST(num_active_speakers AS INTEGER)
                    AS num_active_speakers,
                CAST(audio_duration_sec AS DOUBLE)
                    AS audio_duration_sec,
                CAST(sample_rate_hz AS INTEGER)
                    AS sample_rate_hz,
                CAST(channels AS INTEGER)
                    AS channels,
                CAST(segment_count AS INTEGER)
                    AS segment_count,
                CAST(audio_size_bytes AS BIGINT)
                    AS audio_size_bytes
            FROM read_csv_auto(?)
            """,
            [str(input_dir / "meeting_metadata.csv")],
        )

        # -------------------------------------------------
        # DIMENSION: speakers
        # -------------------------------------------------

        con.execute(
            """
            CREATE TABLE dim_speakers AS
            SELECT
                row_number() OVER (
                    ORDER BY meeting_id, speaker
                ) AS speaker_key,
                meeting_id,
                speaker AS speaker_id,
                CAST(n_segments AS INTEGER)
                    AS n_segments,
                CAST(speech_sec AS DOUBLE)
                    AS speech_sec,
                CAST(speech_min AS DOUBLE)
                    AS speech_min
            FROM read_csv_auto(?)
            """,
            [str(input_dir / "speaker_stats.csv")],
        )

        # -------------------------------------------------
        # FACT: validation issues
        # -------------------------------------------------

        con.execute(
            """
            CREATE TABLE fact_validation_issues AS
            SELECT *
            FROM read_csv_auto(
                ?,
                all_varchar=true
            )
            """,
            [str(input_dir / "validation_issues.csv")],
        )

        # -------------------------------------------------
        # Pipeline run metadata
        # -------------------------------------------------

        summary_path = (
            input_dir / "transformation_summary.json"
        )

        summary = json.loads(
            summary_path.read_text(encoding="utf-8")
        )

        con.execute(
            """
            CREATE TABLE pipeline_runs (
                run_id VARCHAR,
                generated_at TIMESTAMP,
                dataset VARCHAR,
                sample_id VARCHAR,
                meetings INTEGER,
                annotation_files INTEGER,
                segments BIGINT,
                validation_issues INTEGER,
                excluded_segments INTEGER,
                clipped_segments INTEGER,
                status VARCHAR
            )
            """
        )

        run_id = (
            "ami_full_170_"
            + datetime.now(timezone.utc).strftime(
                "%Y%m%dT%H%M%SZ"
            )
        )

        con.execute(
            """
            INSERT INTO pipeline_runs
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                summary["generated_at"],
                summary["dataset"],
                summary["sample_id"],
                summary["meetings"],
                summary["annotation_files"],
                summary["segments"],
                summary["validation_issues"],
                summary["excluded_segments"],
                summary["clipped_segments"],
                "SUCCESS",
            ],
        )

        # -------------------------------------------------
        # Analytical view
        # -------------------------------------------------

        con.execute(
            """
            CREATE VIEW vw_meeting_summary AS
            SELECT
                m.meeting_id,
                m.num_active_speakers,
                m.audio_duration_sec,
                m.segment_count,
                COUNT(s.segment_id)
                    AS warehouse_segment_count,
                ROUND(
                    SUM(s.duration_sec),
                    3
                ) AS total_speech_sec
            FROM dim_meetings m
            LEFT JOIN fact_speaker_segments s
                ON m.meeting_id = s.meeting_id
            GROUP BY
                m.meeting_id,
                m.num_active_speakers,
                m.audio_duration_sec,
                m.segment_count
            """
        )

        # -------------------------------------------------
        # Warehouse validation
        # -------------------------------------------------

        meeting_count = con.execute(
            "SELECT COUNT(*) FROM dim_meetings"
        ).fetchone()[0]

        segment_count = con.execute(
            "SELECT COUNT(*) "
            "FROM fact_speaker_segments"
        ).fetchone()[0]

        issue_count = con.execute(
            "SELECT COUNT(*) "
            "FROM fact_validation_issues"
        ).fetchone()[0]

        speaker_count = con.execute(
            "SELECT COUNT(*) FROM dim_speakers"
        ).fetchone()[0]

        LOG.info(
            "Warehouse counts: "
            "meetings=%d segments=%d "
            "speakers=%d issues=%d",
            meeting_count,
            segment_count,
            speaker_count,
            issue_count,
        )

        # Compare warehouse counts with transformation.
        if meeting_count != summary["meetings"]:
            raise RuntimeError(
                "Warehouse meeting count does not "
                "match transformation summary."
            )

        if segment_count != summary["segments"]:
            raise RuntimeError(
                "Warehouse segment count does not "
                "match transformation summary."
            )

        if issue_count != summary["validation_issues"]:
            raise RuntimeError(
                "Warehouse validation issue count "
                "does not match transformation summary."
            )

        con.execute("CHECKPOINT")

    finally:
        con.close()

    # -----------------------------------------------------
    # Upload warehouse to GCS
    # -----------------------------------------------------

    client = storage.Client()
    bucket = client.bucket(bucket_name)

    remote_path = (
        f"{output_prefix.strip('/')}/warehouse/"
        "meeting_intelligence.duckdb"
    )

    blob = bucket.blob(remote_path)

    blob.upload_from_filename(
        str(warehouse_path)
    )


    LOG.info(
        "Uploaded warehouse to gs://%s/%s",
        bucket_name,
        remote_path,
    )

    LOG.info("DUCKDB WAREHOUSE BUILD COMPLETE")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input-dir",
        required=True,
    )

    parser.add_argument(
        "--warehouse-path",
        required=True,
    )

    parser.add_argument(
        "--bucket",
        required=True,
    )

    parser.add_argument(
        "--output-prefix",
        required=True,
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s %(levelname)s %(message)s"
        ),
    )

    build_warehouse(
        input_dir=Path(args.input_dir),
        warehouse_path=Path(
            args.warehouse_path
        ),
        bucket_name=args.bucket,
        output_prefix=args.output_prefix,
    )


if __name__ == "__main__":
    main()
