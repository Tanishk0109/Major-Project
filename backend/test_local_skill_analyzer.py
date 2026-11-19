from app.local_skill_analyzer import analyze_skills_locally


def test_local_analyzer_keeps_evidence_and_relationships():
    result = analyze_skills_locally(
        "PROJECTS\n"
        "Crop Yield Prediction System\n"
        "Built using Python, Pandas, and Random Forest. "
        "The model predicts crop yield from rainfall."
    )

    names = {skill["name"] for skill in result["skills"]}
    assert {"Python", "Pandas", "Random Forest"} <= names
    assert "Django" not in names
    assert any(
        relationship["object"] == "Python"
        for relationship in result["relationships"]
    )
    assert result["provider"] == "local"


def test_local_analyzer_does_not_infer_frameworks_from_languages():
    result = analyze_skills_locally("Technical Skills\nPython, JavaScript")

    assert {skill["name"] for skill in result["skills"]} == {
        "Python",
        "JavaScript",
    }
    assert result["relationships"] == []
