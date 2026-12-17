from types import SimpleNamespace
from src.llm.hello import hello

class FakeClient:
    def __init__(self):
        self.kwargs = None
        self.chat = SimpleNamespace(completions=self)
    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ready"))])

def test_hello_asks_for_ready():
    fake = FakeClient()
    assert hello(fake, "openrouter/free") == "ready"
    assert fake.kwargs["model"] == "openrouter/free"
    assert fake.kwargs["messages"] == [{"role": "user", "content": "Reply with exactly the word: ready"}]
