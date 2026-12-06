import os

import pytest

# Downloads/loads the real model, so it only runs when asked: RUN_MODEL_TESTS=1 pytest
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_MODEL_TESTS") != "1", reason="set RUN_MODEL_TESTS=1 to run"
)


def test_real_model_gets_obvious_cases_right():
    from app.model import TransformerSentimentModel

    model = TransformerSentimentModel()
    positive, negative = model.predict(
        ["I absolutely love this, best day ever!", "This is terrible, I hate it."]
    )
    assert positive.label == "positive" and positive.score > 0.5
    assert negative.label == "negative" and negative.score < -0.5
