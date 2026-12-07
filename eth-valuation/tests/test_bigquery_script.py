"""Script BigQuery (exécuté en local) : constantes et logique de décodage vérifiées sur des journaux réels."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bq", ROOT / "scripts" / "bigquery_extract.py")
bq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bq)
LOGS = json.loads((Path(__file__).parent / "fixtures" / "deposit_logs.json").read_text())


def sql_amount_gwei(data: str) -> int:
    """Équivalent Python de l'expression SQL :
    CAST(CONCAT('0x', TO_HEX(REVERSE(FROM_HEX(SUBSTR(data, AMOUNT_HEX_POS + 3, 16))))) AS INT64)"""
    start = bq.AMOUNT_HEX_POS + 3 - 1  # SUBSTR est 1-indexé
    return int.from_bytes(bytes.fromhex(data[start:start + 16]), "little")


def abi_amount_gwei(data: str) -> int:
    """Décodage ABI complet (offset dynamique du 3e argument `amount`)."""
    d = data[2:]
    off = int(d[2 * 64:3 * 64], 16)
    ln = int(d[2 * off:2 * off + 64], 16)
    return int.from_bytes(bytes.fromhex(d[2 * off + 64:2 * off + 64 + 2 * ln]), "little")


def test_deposit_logs_match_constants():
    for log in LOGS:
        assert log["address"].lower() == bq.DEPOSIT_CONTRACT
        assert log["topics"][0] == bq.DEPOSIT_TOPIC


def test_sql_amount_parsing_equals_abi_decoding():
    for log in LOGS:
        got = sql_amount_gwei(log["data"])
        assert got == abi_amount_gwei(log["data"])
        assert 10**9 <= got <= 2048 * 10**9  # 1 à 2 048 ETH (plafond EIP-7251)


def test_queries_filter_on_partition_and_end_date():
    for name, q in bq.QUERIES.items():
        assert "@end_date" in q, name
        assert ("block_timestamp >=" in q) or ("timestamp >=" in q), name
