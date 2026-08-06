"""Fetch openFDA drug label text and RxClass pharmacologic class data for the
substances in data/substances.py. Writes raw responses to data/raw/, which is
committed: this runs once, not at request time.

Usage: uv run python scripts/fetch_reference.py
"""

import json
import logging
import time
from pathlib import Path

import httpx

from data.substances import SUBSTANCES

logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OPENFDA_LABEL_URL = "https://api.fda.gov/drug/label.json"
RXCLASS_URL = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json"
REQUEST_DELAY_SECONDS = 0.3

# openFDA's openfda.generic_name does not always match our substance id.
OPENFDA_NAME_OVERRIDES = {
    "levodopa-carbidopa": "CARBIDOPA AND LEVODOPA",
}

type JsonValue = dict[str, JsonValue] | list[JsonValue] | str | int | float | bool | None


def fetch_openfda_label(
    client: httpx.Client, generic_name: str
) -> dict[str, JsonValue] | None:
    response = client.get(
        OPENFDA_LABEL_URL,
        params={"search": f'openfda.generic_name:"{generic_name}"', "limit": 1},
    )
    if response.status_code == 404:
        logger.warning("no openFDA label found for %s", generic_name)
        return None
    response.raise_for_status()
    return response.json()


def fetch_rxclass(client: httpx.Client, drug_name: str) -> dict[str, JsonValue] | None:
    response = client.get(RXCLASS_URL, params={"drugName": drug_name})
    if response.status_code == 404:
        logger.warning("no RxClass entry found for %s", drug_name)
        return None
    response.raise_for_status()
    return response.json()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    openfda_dir = RAW_DIR / "openfda"
    rxclass_dir = RAW_DIR / "rxclass"
    openfda_dir.mkdir(parents=True, exist_ok=True)
    rxclass_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=30.0) as client:
        for substance in SUBSTANCES:
            query_name = OPENFDA_NAME_OVERRIDES.get(substance.id, substance.name)
            label = fetch_openfda_label(client, query_name)
            if label is not None:
                (openfda_dir / f"{substance.id}.json").write_text(json.dumps(label, indent=2))
                logger.info("wrote openFDA label for %s", substance.id)
            time.sleep(REQUEST_DELAY_SECONDS)

            rxclass = fetch_rxclass(client, substance.name)
            if rxclass is not None:
                (rxclass_dir / f"{substance.id}.json").write_text(json.dumps(rxclass, indent=2))
                logger.info("wrote RxClass data for %s", substance.id)
            time.sleep(REQUEST_DELAY_SECONDS)


if __name__ == "__main__":
    main()
