"""Tests for structured question-number extraction."""

from app.services.pdf_service import ExtractedPage
from app.services.question_number_service import QuestionNumberService


def test_extracts_all_common_question_formats() -> None:
    svc = QuestionNumberService()
    pages = [
        ExtractedPage(
            page_number=1,
            text=(
                "Statistics Practice Sheet\n"
                "Page 1\n"
                "Q1. Define probability.\n"
                "Q.2) Explain the binomial distribution.\n"
                "Question 3: What is the normal distribution?\n"
                "Question No. 4. Explain hypothesis testing in detail.\n"
                "5) What is regression analysis and\n"
                "how are normal equations derived?\n"
                "In chapter 5 we saw values like 5.4 and year 2025.\n"
            ),
        )
    ]

    r1 = svc.find_question(pages, 1)
    assert r1.status == "found"
    assert r1.selected is not None
    assert "Define probability." in r1.selected.question_text

    r2 = svc.find_question(pages, 2)
    assert r2.status == "found"
    assert r2.selected is not None
    assert "binomial distribution" in r2.selected.question_text

    r3 = svc.find_question(pages, 3)
    assert r3.status == "found"
    assert r3.selected is not None
    assert "normal distribution" in r3.selected.question_text

    r4 = svc.find_question(pages, 4)
    assert r4.status == "found"
    assert r4.selected is not None
    assert "hypothesis testing" in r4.selected.question_text

    r5 = svc.find_question(pages, 5)
    assert r5.status == "found"
    assert r5.selected is not None
    assert "regression analysis" in r5.selected.question_text
    assert "normal equations derived?" in r5.selected.question_text
    assert "2025" not in r5.selected.question_text


def test_does_not_match_plain_inline_digits_or_decimals() -> None:
    svc = QuestionNumberService()
    pages = [
        ExtractedPage(
            page_number=2,
            text=(
                "Section 1 Introduction\n"
                "In 5 experiments the mean was 5.25 and p < 0.05.\n"
                "5.1 Overview of variance.\n"
                "Page 5\n"
                "5. 12.4 18.9 22.1\n"
            ),
        )
    ]

    res = svc.find_question(pages, 5)
    assert res.status == "not_found"


def test_detects_ambiguous_duplicate_question_numbers() -> None:
    svc = QuestionNumberService()
    pages = [
        ExtractedPage(page_number=1, text="PART A\n1. Define sample space.\n"),
        ExtractedPage(page_number=2, text="PART B\n1. Explain Bayes theorem.\n"),
    ]

    res = svc.find_question(pages, 1)
    assert res.status == "ambiguous"
    assert len(res.candidates) == 2
    assert res.candidates[0].page_number == 1
    assert res.candidates[1].page_number == 2


def test_prefers_explicit_q_marker_over_plain_numbered_subpoint() -> None:
    svc = QuestionNumberService()
    pages = [
        ExtractedPage(
            page_number=1,
            text=(
                "Q5. Explain correlation coefficient.\n"
                "Ans: Properties include:\n"
                "5. It lies between -1 and +1.\n"
            ),
        )
    ]

    res = svc.find_question(pages, 5)
    assert res.status == "found"
    assert res.selected is not None
    assert "correlation coefficient" in res.selected.question_text
