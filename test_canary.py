
from canary_controller import should_stop

# Test 1: High canary error rate - STOP expected
result1 = should_stop(
    1.0, 0.2, 250, 2.5, 200, 0.2
)
assert result1 is True
print("Test 1 PASSED: High error rate detected")

# Test 2: Low canary error rate - GO expected
result2 = should_stop(
    0.25, 0.2, 250, 2.5, 200, 0.2
)
assert result2 is False
print("Test 2 PASSED: Low error rate allowed")

# Test 3: Insufficient requests - GO expected
result3 = should_stop(
    1.0, 0.2, 50, 2.5, 200, 0.2
)
assert result3 is False
print("Test 3 PASSED: Minimum request condition checked")

print("\nAll 3 test cases passed successfully!")
