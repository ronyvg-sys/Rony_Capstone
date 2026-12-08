
from Week14_Package.src.agents.defenses import (
    DefensePolicy,
    CircuitBreaker,
    RateLimited,
    PermanentError,
    retry_with_backoff,
)

# Test 1: Retry after two rate-limit failures
calls = {"n": 0}
sleeps = []

def flaky_call():
    calls["n"] += 1
    if calls["n"] <= 2:
        raise RateLimited("HTTP 429")
    return "Success"

result = retry_with_backoff(
    flaky_call,
    attempts=3,
    base=0.2,
    sleep=lambda delay: sleeps.append(delay),
)

print("Retry result:", result)
print("Attempts:", calls["n"])
print("Backoff:", sleeps)

assert result == "Success"
assert calls["n"] == 3
assert sleeps == [0.2, 0.4]


# Test 2: Permanent error must not retry
calls = {"n": 0}

def permanent_failure():
    calls["n"] += 1
    raise PermanentError("Invalid arguments")

try:
    retry_with_backoff(
        permanent_failure,
        attempts=3,
        sleep=lambda _: None,
    )
except PermanentError:
    print("Permanent error: fast-fail confirmed")

assert calls["n"] == 1


# Test 3: Permissioning blocks email
policy = DefensePolicy(sleep=lambda _: None)

result, status = policy.guard(
    "send_email",
    lambda: "Email sent",
)

print("Permissioning:", status)
print("Observation:", result)

assert status == "blocked"


# Test 4: Circuit breaker
breaker = CircuitBreaker(fail_max=3)

for i in range(3):
    try:
        breaker.call(
            lambda: (_ for _ in ()).throw(
                TimeoutError("Database timeout")
            )
        )
    except TimeoutError:
        pass

print("Circuit state after failures:", breaker.state)

assert breaker.state == "open"


print("\nAll manual defense tests passed.")
