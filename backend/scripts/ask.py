"""Ask one question through the real pipeline.

Usage: python backend/scripts/ask.py "What does EAST recommend for blunt splenic injury?"
"""

import json
import sys

from trauma_copilot.pipeline.answer import answer_question


question = " ".join(sys.argv[1:]) or "What is the protocol for VTE prophylaxis?"
print(json.dumps(answer_question(question), indent=2))
