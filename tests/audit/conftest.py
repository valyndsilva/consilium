import pytest

from scripts.sample_patients import (
    REFERENCE_DATE,
    clean_patient,
    planted_conflicts_patient,
)


@pytest.fixture
def reference_date():
    return REFERENCE_DATE


@pytest.fixture
def planted():
    return planted_conflicts_patient()


@pytest.fixture
def clean():
    return clean_patient()
