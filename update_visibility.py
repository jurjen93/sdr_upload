from argparse import ArgumentParser
from sdr_requests.SDRsession import UploadRecord


def get_args():
    """Parse command line arguments"""
    parser = ArgumentParser(description="Change the visibility of SURF SDR records (or collections), e.g. from restricted to public.")
    parser.add_argument("--record-ids", nargs="+", required=True, help="ID(s) of the record(s) or collection(s) to update (draft or published).")
    parser.add_argument("--target", choices=["files", "record", "both"], default="both", help="What to change: the files, the record (metadata page) or both. Default: both.")
    parser.add_argument("--visibility", choices=["public", "restricted"], default="public", help="New visibility. Default: public.")
    parser.add_argument("--publish", action="store_true", help="Also publish records that are still unpublished drafts. Published records are always re-published to apply the change.")
    parser.add_argument("--dry-run", action="store_true", help="Only show what would change.")
    # Configuration
    parser.add_argument("--token", required=True, help="Path to SDR token file.")
    parser.add_argument("--url", default="https://sdr-acc.repository.surf.nl", help="Base URL for the SDR instance.")

    return parser.parse_args()


def main():
    args = get_args()

    record_access = args.visibility if args.target in ("record", "both") else None
    files_access = args.visibility if args.target in ("files", "both") else None

    SDRsesh = UploadRecord(args.url, args.token)

    changed, failed = [], []
    for record_id in args.record_ids:
        try:
            if SDRsesh.set_access(record_id, record_access, files_access,
                                  publish=args.publish, dry_run=args.dry_run):
                changed.append(record_id)
        except Exception as e:
            print(f"ERROR for {record_id}: {e}")
            failed.append(record_id)

    print(f"\nChanged: {len(changed)}, failed: {len(failed)}, total: {len(args.record_ids)}")
    if failed:
        print(f"Failed IDs: {' '.join(failed)}")


if __name__ == "__main__":
    main()
