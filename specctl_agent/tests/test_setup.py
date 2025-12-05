"""
Basic test to verify testing infrastructure is set up correctly.
"""
import pytest


def test_imports():
    """Test that basic imports work."""
    import specctl_agent
    assert specctl_agent.__version__ == "0.1.0"


def test_pytest_working():
    """Test that pytest is working."""
    assert True


@pytest.mark.property
def test_hypothesis_available():
    """Test that hypothesis is available for property-based testing."""
    from hypothesis import given
    from hypothesis import strategies as st
    
    @given(st.integers())
    def property_test(x):
        assert isinstance(x, int)
    
    property_test()
