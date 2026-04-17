"""Tests for the thread-safe ``runtime_stats`` in-memory store."""

from __future__ import annotations

import threading

from estimator_pkg.runtime_stats import (
    load_stats_docs_sync,
    record_run_sample_sync,
    reset_for_tests,
)


class TestRecordAndLoad:
    def setup_method(self) -> None:
        reset_for_tests()

    def test_first_record_seeds_bucket(self) -> None:
        record_run_sample_sync(
            channel_category="news",
            pipeline_kind="search_fetch",
            target_size_bucket="1-10",
            tier="Investigator",
            p50_seconds=2.0,
        )
        docs = load_stats_docs_sync()
        assert len(docs) == 1
        assert docs[0]["p50_seconds"] == 2.0
        assert docs[0]["sample_count"] == 1

    def test_repeat_record_converges(self) -> None:
        for _ in range(20):
            record_run_sample_sync(
                channel_category="news",
                pipeline_kind="search_fetch",
                target_size_bucket="1-10",
                tier="Investigator",
                p50_seconds=3.0,
            )
        docs = load_stats_docs_sync()
        assert len(docs) == 1
        assert docs[0]["sample_count"] == 20
        assert abs(docs[0]["p50_seconds"] - 3.0) < 0.1


class TestConcurrency:
    def setup_method(self) -> None:
        reset_for_tests()

    def test_concurrent_writes_dont_lose_samples(self) -> None:
        def writer() -> None:
            for _ in range(50):
                record_run_sample_sync(
                    channel_category="news",
                    pipeline_kind="search_fetch",
                    target_size_bucket="1-10",
                    tier="Investigator",
                    p50_seconds=2.0,
                )

        threads = [threading.Thread(target=writer) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        docs = load_stats_docs_sync()
        assert len(docs) == 1
        assert docs[0]["sample_count"] == 200
