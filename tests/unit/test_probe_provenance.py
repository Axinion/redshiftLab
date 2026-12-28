import csv
import io
import urllib.error
from unittest.mock import MagicMock

import pytest

from redshiftlab.data.probe import catalog_query, parse_metadata, request_csv
from redshiftlab.data.schema import FIELDS
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import create_bundle, verify_bundle


def metadata_payload():
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["table_name", "column_name", "datatype", "unit"])
    seen = set()
    for f in FIELDS:
        if f.required:
            pair = (f"desi_dr1.{f.table}", f.source)
            if pair not in seen:
                dtype = {
                    "int64": "long",
                    "float64": "double",
                    "boolean": "boolean",
                    "string": "char",
                }
                writer.writerow([*pair, dtype[f.dtype], ""])
                seen.add(pair)
    return stream.getvalue().encode()


def test_query_only_after_complete_metadata(cfg):
    snapshot = parse_metadata(metadata_payload(), cfg)
    query, mapping = catalog_query(cfg, snapshot)
    assert query.startswith("SELECT ") and query.endswith("LIMIT 5")
    assert "\\n" not in query
    assert "\nFROM desi_dr1.zpix" in query
    assert "JOIN desi_dr1.photometry AS p ON z.targetid = p.targetid" in query
    assert "p.ra AS ra_deg" in query
    assert "p.flux_ivar_w1 AS ivar_w1" in query
    assert "objtype" not in query
    assert mapping["target_id"]["column"] == "targetid"
    assert "photsys" not in mapping
    with pytest.raises(RedshiftLabError, match="absent"):
        parse_metadata(metadata_payload().replace(b"flux_w2", b"missing_w2"), cfg)


def test_metadata_error_or_truncation_is_not_schema(cfg):
    with pytest.raises(RedshiftLabError):
        parse_metadata(b"<html>not a schema</html>", cfg)
    with pytest.raises(RedshiftLabError):
        parse_metadata(b"table_name,column_name,datatype,unit\n", cfg)


def test_floating_point_identity_source_is_rejected(cfg):
    with pytest.raises(RedshiftLabError, match="Incompatible"):
        parse_metadata(metadata_payload().replace(b"targetid,long", b"targetid,double"), cfg)


def test_transport_refuses_unbounded_maxrec(cfg):
    with pytest.raises(RedshiftLabError, match="row bound"):
        request_csv("SELECT TOP 100000 x FROM t", cfg, max_rows=100000)


def test_offline_switch_prevents_http(cfg, monkeypatch):
    called = MagicMock()
    monkeypatch.setattr("urllib.request.urlopen", called)
    with pytest.raises(RedshiftLabError, match="Network disabled"):
        request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    called.assert_not_called()


def test_transport_byte_cap_and_request_timeout(cfg, monkeypatch):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE")
    response = MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = cfg.endpoint
    response.read.return_value = b"x" * (cfg.resources.max_response_bytes + 1)
    response.headers = {"Content-Type": "text/csv"}
    opener = MagicMock(return_value=response)
    monkeypatch.setattr("urllib.request.urlopen", opener)
    with pytest.raises(RedshiftLabError, match="byte cap"):
        request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    assert opener.call_args.kwargs["timeout"] == cfg.resources.timeout_seconds


def test_nonretryable_http_rejected(cfg, monkeypatch):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE")
    opener = MagicMock(side_effect=urllib.error.HTTPError(cfg.endpoint, 403, "no", {}, None))
    monkeypatch.setattr("urllib.request.urlopen", opener)
    with pytest.raises(RedshiftLabError, match="HTTP 403"):
        request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    assert opener.call_count == 1


def test_retry_is_bounded(cfg, monkeypatch):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE")
    opener = MagicMock(side_effect=TimeoutError("synthetic timeout"))
    sleep = MagicMock()
    monkeypatch.setattr("urllib.request.urlopen", opener)
    monkeypatch.setattr("time.sleep", sleep)
    with pytest.raises(RedshiftLabError, match="synthetic timeout"):
        request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    assert opener.call_count == 2
    sleep.assert_called_once_with(1)


def test_raw_bundle_immutable_and_hash_verified(tmp_path):
    bundle = create_bundle(
        tmp_path,
        "test-run",
        {"response.csv": b"synthetic\n"},
        {"kind": "fixture", "status": "success"},
    )
    verify_bundle(bundle)
    with pytest.raises(RedshiftLabError, match="immutable"):
        create_bundle(tmp_path, "test-run", {}, {})
    (bundle / "response.csv").write_bytes(b"changed\n")
    with pytest.raises(RedshiftLabError, match="integrity mismatch"):
        verify_bundle(bundle)


def test_bundle_path_cannot_escape_root(tmp_path):
    with pytest.raises(RedshiftLabError):
        create_bundle(tmp_path, "../outside", {}, {})
    with pytest.raises(RedshiftLabError):
        create_bundle(tmp_path, "valid", {"../outside": b""}, {})


def test_official_json_metadata_projection_and_adql_types(cfg, monkeypatch):
    import json
    from urllib.parse import parse_qs, urlsplit

    from redshiftlab.data.probe import Response, _json_metadata

    rows = list(csv.DictReader(io.StringIO(metadata_payload().decode())))
    calls = []

    def request(url, data, config, endpoint, headers):
        table = parse_qs(urlsplit(url).query)["value"][0]
        calls.append(table)
        data_rows = [
            dict(row, datatype="adql:" + row["datatype"].upper())
            for row in rows
            if row["table_name"] == table
        ]
        return Response(
            json.dumps({"data": data_rows}).encode(),
            "2026-12-25T00:00:00Z",
            "application/json",
            1,
            0.01,
        )

    monkeypatch.setattr("redshiftlab.data.probe._request", request)
    payload, raw_files, requests = _json_metadata(cfg)
    snapshot = parse_metadata(payload, cfg)
    assert calls == ["desi_dr1.zpix", "desi_dr1.photometry"]
    assert len(raw_files) == len(requests) == 2
    assert snapshot["tables"]["desi_dr1.zpix"]["targetid"]["datatype"] == "adql:LONG"


def test_wrong_table_in_json_schema_is_rejected(cfg, monkeypatch):
    from redshiftlab.data.probe import Response, _json_metadata

    monkeypatch.setattr(
        "redshiftlab.data.probe._request",
        lambda *args: Response(
            b'{"data":[{"table_name":"desi_dr2.zpix"}]}',
            "2026-12-25T00:00:00Z",
            "application/json",
            1,
            0.01,
        ),
    )
    with pytest.raises(RedshiftLabError, match="wrong table"):
        _json_metadata(cfg)


def test_sql_limit_is_required_before_network(cfg):
    with pytest.raises(RedshiftLabError, match="LIMIT"):
        request_csv("SELECT x FROM t", cfg, max_rows=100)
    with pytest.raises(RedshiftLabError, match="LIMIT"):
        request_csv("SELECT x FROM t LIMIT 101", cfg, max_rows=100)


def test_invalid_catalog_response_is_preserved(cfg, tmp_path, monkeypatch):
    import json

    from redshiftlab.data.probe import Response, live_catalog

    snapshot = parse_metadata(metadata_payload(), cfg)
    path = tmp_path / "schema.json"
    path.write_text(json.dumps(snapshot))
    monkeypatch.setattr("redshiftlab.data.probe.load_snapshot", lambda *args: snapshot)
    monkeypatch.setattr(
        "redshiftlab.data.probe.request_csv",
        lambda *args, **kwargs: Response(
            b"not,a,canonical,header\n1,2,3,4\n",
            "2026-12-25T00:00:00Z",
            "text/csv",
            1,
            0.01,
        ),
    )
    with pytest.raises(RedshiftLabError, match="immutable raw evidence"):
        live_catalog(cfg, tmp_path, "invalid-catalog", path)
    bundle = tmp_path / "data/raw/invalid-catalog"
    manifest = verify_bundle(bundle)
    assert manifest["status"] == "failed"
    assert manifest["row_count"] is None
    assert (bundle / "response.csv").read_bytes().startswith(b"not,a,canonical")


@pytest.mark.parametrize("content_type", ["text/csv", "text/html; charset=UTF-8"])
def test_csv_content_not_rejected_for_legacy_mime(cfg, monkeypatch, content_type):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE")
    response = MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = cfg.endpoint
    response.read.return_value = b"a,b\n1,2\n"
    response.headers = {"Content-Type": content_type}
    monkeypatch.setattr("urllib.request.urlopen", MagicMock(return_value=response))
    result = request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    assert result.body == b"a,b\n1,2\n"


def test_real_html_body_is_retained_in_error(cfg, monkeypatch):
    from redshiftlab.errors import InvalidResponseError

    monkeypatch.delenv("REDSHIFTLAB_OFFLINE")
    response = MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = cfg.endpoint
    response.read.return_value = b"<html>synthetic error</html>"
    response.headers = {"Content-Type": "text/plain"}
    monkeypatch.setattr("urllib.request.urlopen", MagicMock(return_value=response))
    with pytest.raises(InvalidResponseError) as error:
        request_csv("SELECT x FROM t LIMIT 1", cfg, max_rows=1)
    assert error.value.body == b"<html>synthetic error</html>"
