from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.rag.matcher import _compute_keyword_signals, run_hybrid_match
from app.schemas import BulletRewrite, MatchAnalysisLLMOutput, MatchedEvidence


def test_keyword_overlap_respects_word_boundaries():
    parsed_resume = {
        "summary": "Backend engineer building JWT auth APIs.",
        "skills": ["Python", "FastAPI", "MongoDB"],
    }
    score, matched, missing = _compute_keyword_signals(
        parsed_resume=parsed_resume,
        must_have=["Python", "Go", "JWT"],
        nice_to_have=["Docker"],
        retrieved_texts=[],
    )

    # 'Go' must NOT falsely match 'MongoDB'; 'JWT' matches from summary
    assert matched == ["Python", "JWT"]
    assert missing == ["Go"]
    # 2/3 must-have (66.7% * 0.75 = 50.0) + 0/1 nice-to-have (0) = 50.0
    assert score == 50.0


def test_run_hybrid_match_enforces_user_and_resume_qdrant_filter():
    fake_point = SimpleNamespace(
        id="pt-1",
        score=0.9,
        payload={"section": "projects", "text": "Built FastAPI JWT backend with MySQL"},
    )
    fake_qdrant_resp = SimpleNamespace(points=[fake_point])

    fake_llm_output = MatchAnalysisLLMOutput(
        summary="Strong Python and FastAPI fit.",
        matched_items=[
            MatchedEvidence(
                requirement="FastAPI",
                resume_evidence="Built FastAPI JWT backend with MySQL",
                similarity_score=0.9,
            )
        ],
        missing_skills=["Redis"],
        bullet_rewrites=[
            BulletRewrite(
                original="Built FastAPI JWT backend",
                improved="Built FastAPI JWT backend serving 10k req/day with MySQL",
                reason="Adds scale context",
            )
        ],
    )
    fake_structured_llm = MagicMock()
    fake_structured_llm.invoke.return_value = fake_llm_output

    with (
        patch("app.rag.matcher.embed_query", return_value=[0.1] * 384),
        patch("app.rag.matcher.qdrant_client") as mock_qdrant,
        patch("app.rag.matcher.get_structured_llm", return_value=fake_structured_llm),
    ):
        mock_qdrant.query_points.return_value = fake_qdrant_resp

        report, trace = run_hybrid_match(
            user_id=42,
            resume_id=7,
            parsed_resume={"summary": "", "skills": ["Python", "FastAPI"]},
            parsed_jd={
                "must_have_skills": ["Python", "FastAPI"],
                "nice_to_have_skills": [],
                "responsibilities": [],
            },
        )

    assert report["keyword_score"] == 100.0
    assert report["semantic_score"] == 90.0
    assert report["overall_score"] == 95.5
    assert trace["pipeline_type"] == "hybrid_match"
    assert len(trace["retrieved_chunks"]) == 2

    # Confirm every Qdrant query enforced user_id == 42 and resume_id == 7
    call_kwargs = mock_qdrant.query_points.call_args.kwargs
    must_filters = {c.key: c.match.value for c in call_kwargs["query_filter"].must}
    assert must_filters == {"user_id": 42, "resume_id": 7}
