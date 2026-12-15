from argparse import ArgumentParser
import json
import sys
from os import makedirs, path
import requests
from sdr_requests.SDRsession import UploadRecord


INSERTED_KEYS = ["metadata", "custom_fields", "access", "pids"]


def get_args():
    """Parse command line arguments"""
    parser = ArgumentParser(description="Extract the inserted metadata of SURF SDR records.")
    parser.add_argument("--record-ids", nargs="+", required=True, help="ID(s) of the record(s) to read.")
    parser.add_argument("--draft", action="store_true", help="Read the draft instead of the published record.")
    parser.add_argument("--no-files", action="store_true", help="Skip the list of uploaded files.")
    parser.add_argument("--full", action="store_true", help="Return the full API response.")
    parser.add_argument("--output-dir", default=".", help="Folder for the <record_id>_metadata.json files.")
    parser.add_argument("--token", required=True, help="Path to SDR token file.")
    parser.add_argument("--url", default="https://sdr-acc.repository.surf.nl", help="Base URL for the SDR instance.")
    return parser.parse_args()


def fetch(SDRsesh, endpoint):
    """GET an endpoint, return (status_code, json or None)"""
    r = requests.get(f"{SDRsesh.BASE_URL}/api/records/{endpoint}",
                     headers=SDRsesh.headers, verify=False)
    return r.status_code, (r.json() if r.ok else None)


def get_record_or_draft(SDRsesh, record_id, draft=False):
    """Fetch the published record, or the draft if requested or not published."""
    if not draft:
        status, record = fetch(SDRsesh, record_id)
        if record is not None:
            return record, False
        print(f"{record_id}: no published record ({status}), trying draft...", file=sys.stderr)

    status, record = fetch(SDRsesh, f"{record_id}/draft")
    if record is None:
        raise RuntimeError(f"{record_id} not found as record or draft ({status}) on {SDRsesh.BASE_URL}")
    return record, True


def get_file_entries(SDRsesh, record_id, is_draft):
    """List uploaded files with size and checksum."""
    endpoint = f"{record_id}/draft/files" if is_draft else f"{record_id}/files"
    status, files = fetch(SDRsesh, endpoint)
    if files is None:
        print(f"{record_id}: could not list files ({status})", file=sys.stderr)
        return []
    return [{"key": e.get("key"), "size": e.get("size"),
             "checksum": e.get("checksum"), "status": e.get("status")}
            for e in files.get("entries", [])]


def extract_metadata(SDRsesh, record_id, draft=False, files=True, full=False):
    """Collect the inserted metadata of one record."""
    record, is_draft = get_record_or_draft(SDRsesh, record_id, draft)

    if full:
        result = record
    else:
        result = {"id": record.get("id"),
                  "parent_id": record.get("parent", {}).get("id"),
                  "is_draft": is_draft,
                  "is_published": record.get("is_published"),
                  "version": record.get("versions", {}).get("index"),
                  "url": record.get("links", {}).get("self_html")}
        for key in INSERTED_KEYS:
            result[key] = record.get(key, {})

    if files and record.get("files", {}).get("enabled", False):
        result["file_entries"] = get_file_entries(SDRsesh, record_id, is_draft)

    return result


def main():
    args = get_args()
    SDRsesh = UploadRecord(args.url, args.token)

    makedirs(args.output_dir, exist_ok=True)

    failed = []
    for record_id in args.record_ids:
        try:
            result = extract_metadata(SDRsesh, record_id, args.draft,
                                      not args.no_files, args.full)
        except Exception as e:
            print(f"ERROR for {record_id}: {e}")
            failed.append(record_id)
            continue

        out_file = path.join(args.output_dir, f"{record_id}_metadata.json")
        with open(out_file, "w") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"Wrote {out_file}")

    if failed:
        sys.exit(f"Failed IDs: {' '.join(failed)}")


if __name__ == "__main__":
    main()
