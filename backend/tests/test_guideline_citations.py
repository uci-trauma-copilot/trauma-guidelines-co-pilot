"""Check that the pipeline cites the expected EAST guideline for sample questions.

This calls the real LlamaCloud and ZotGPT APIs, so it is skipped when the API keys are not set.

Run:
    docker compose exec backend pytest backend/tests/test_guideline_citations.py -s
"""

import os
import re

import pytest
from dotenv import load_dotenv

from trauma_copilot.pipeline.answer import answer_question


load_dotenv()

# (question, guideline the answer should cite)
# None means no indexed guideline covers it, so the app should say no recommendation was found.
SAMPLES = [
    (
        "I have a patient with a traumatic brain injury and is intubated and sedated. A CT of the cervical "
        "spine is negative for acute fracture. Do I need an MRI in order to clear the cervical spine?",
        "Cervical Spine Collar Clearance in the Obtunded Adult Blunt Trauma Patient 2015",
    ),
    (
        "I have a patient who jumped from a 4 story building and is found to have an isolated grade IV "
        "splenic laceration with moderate hemoperitoneum and active contrast extravasation. He was initially "
        "hypotensive with systolic pressures in the 80s but after 2 units packed red blood cells his blood "
        "pressure is normal. Should this patient undergo splenectomy, IR embolization or observation?",
        "Splenic Injury, Blunt, Selective Nonoperative Management of 2012",
    ),
    (
        "A patient with a small SAH after a ground level fall normally takes Eliquis at home for atrial "
        "fibrillation. If a CT head at 24 hours is stable when should home Eliquis be resumed?",
        # Expected guideline: "Geriatric Trauma, Evaluation and Management of" (archived on EAST).
        # It is not indexed yet. Replace None with its title once it is added.
        None,
    ),
    (
        "I have a 20 year old patient sustaining a motor vehicle collision that lost pulses in the ambulance "
        "2 minutes prior to arrival to the trauma bay. There are currently no signs of life on presentation "
        "(PEA arrest). Do I perform a thoracotomy?",
        "Emergency Department Thoracotomy 2015",
    ),
    (
        "I have a 14 year old patient who sustained a gunshot wound to the left chest that lost pulses in "
        "the ambulance 1 minute prior arrival to the trauma bay. There are currently no signs of life on "
        "presentation (PEA arrest). Do I perform a thoracotomy?",
        # Expected guideline: "Emergency Department Thoracotomy in Children: A PTS, WTA, and EAST
        # Systematic Review and Practice Management Guideline 2022". It is not indexed yet
        # (no PDF download). Replace None with its title once it is added.
        None,
    ),
    (
        "I have a 36 year old patient with a BCVI grade III injury of the left internal carotid artery after "
        "a motor vehicle collision. Do I manage this patient with antithrombotic therapy or an endovascular stent?",
        "Blunt Cerebrovascular Injury, Evaluation and Management of 2020",
    ),
    (
        "I have a 25 year old female with a Morel-Lavallee lesion of the abdominal wall. She is hemodynamically "
        "stable continues to have drops in hemoglobin that requires transfusion daily. There are no other "
        "sources of bleeding. Interval ultrasound shows a slightly larger heterogenous fluid collection. Her "
        "skin overlying the lesion remains ecchymotic, but is otherwise viable. How is this lesion best managed?",
        None,  # No EAST guideline covers this.
    ),
]


def normalize(title: str) -> str:
    """Compare titles without case, '.pdf', or extra spaces."""
    return " ".join(re.sub(r"\.pdf$", "", title, flags=re.IGNORECASE).casefold().split())


API_KEYS = ("PORTKEY_API_KEY", "LLAMA_CLOUD_API_KEY", "LLAMA_CLOUD_INDEX_ID")


@pytest.mark.skipif(
    not all(os.environ.get(key) for key in API_KEYS),
    reason="Needs PORTKEY_API_KEY, LLAMA_CLOUD_API_KEY, and LLAMA_CLOUD_INDEX_ID",
)

def test_answers_cite_expected_guideline():
    correct = 0
    for question, expected in SAMPLES:
        result = answer_question(question)
        cited = [citation["doc_title"] for citation in result["citations"]]
        if expected is None:
            is_correct = not result["found"]
        else:
            is_correct = result["found"] and normalize(expected) in {normalize(title) for title in cited}
        correct += is_correct

        print(f"\n{'CORRECT' if is_correct else 'WRONG'}: {question[:100]}...")
        print(f"  expected: {expected or 'no recommendation found'}")
        print(f"  cited:    {', '.join(cited) or 'nothing'}")

    print(f"\nCorrectness: {correct}/{len(SAMPLES)} ({correct / len(SAMPLES):.0%})")
    assert correct == len(SAMPLES), f"{len(SAMPLES) - correct} answer(s) did not match the expected guideline"
