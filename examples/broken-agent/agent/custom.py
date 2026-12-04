"""A DataRobot agent entrypoint with a classic mistake: no authorization context."""


def load_model(code_dir):
    return "my-agent"


def chat(completion_create_params, load_model_result, **kwargs):
    # BUG: tools that call external services will fail with
    # "Authorization context not available for tool".
    return {"choices": [{"message": {"content": "hello"}}]}
