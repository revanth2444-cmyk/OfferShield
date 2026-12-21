"""Short-lived isolated document parser worker. No database credentials are passed."""

import json
import sys

from app.services.documents.errors import DocumentProcessingError
from app.services.documents.extraction import extract_document
from app.services.documents.validation import DocumentKind


def main() -> int:
    kind = sys.argv[1] if len(sys.argv) == 2 else ""
    content = sys.stdin.buffer.read()
    try:
        if kind not in {"pdf", "image"}:
            raise DocumentProcessingError(400, "invalid_document")
        result = extract_document(content, kind)  # type: ignore[arg-type]
        payload = {"ok": True, "result": result.model_dump()}
    except DocumentProcessingError as exc:
        payload = {"ok": False, "status_code": exc.status_code, "code": exc.code}
    except Exception:
        payload = {"ok": False, "status_code": 503, "code": "processing_failed"}
    sys.stdout.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())