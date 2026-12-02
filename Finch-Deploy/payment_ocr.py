"""Local OCR and editable INR payment metadata extraction."""
import io
import re
import unicodedata
from datetime import datetime
from decimal import Decimal

import pytesseract
from PIL import Image, ImageOps, UnidentifiedImageError

MONEY = r"(?<!\d)(\d+(?:,\d+)*(?:\.\d{1,2})?)(?![\d.,:/-])"
CURRENCY = r"(?:₹|\b(?:INR|Rs\.?)\s*|[¥₨])"
LABEL = r"(?:transaction amount|(?:total\s+)?amount(?:\s+(?:paid|received|sent|credited|debited))?|paid amount|grand total|total paid|total received)"
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
REF = r"(?:UPI\s+(?:transaction\s+)?(?:ref(?:erence)?(?:\s+(?:no\.?|number|id))?|transaction\s*id|txn\s*id)|transaction\s*(?:id|ref(?:erence)?(?:\s*no\.?)?)|txn\s*(?:id|ref(?:erence)?|no\.?)|reference\s*(?:id|number|no\.?)|bank\s*(?:ref(?:erence)?(?:\s*(?:id|no\.?|number))?|rrn)|RRN|UTR(?:\s*(?:id|no\.?|number))?)"
APPS = {
    "Google Pay": r"\b(?:google\s*pay|gpay)\b",
    "PhonePe": r"\bphone\s*pe\b",
    "Paytm": r"\bpay\s*tm\b",
    "BHIM": r"\bbhim\b",
    "Amazon Pay": r"\bamazon\s*pay\b",
    "WhatsApp Pay": r"\bwhats\s*app\s*pay\b",
    "CRED": r"\bcred\b",
    "MobiKwik": r"\bmobi\s*kwik\b",
    "FamApp": r"\bfam\s*(?:app|pay)\b",
}


def amounts_from(text):
    scored = {}
    secondary_label = r"\b(?:fee|tax|cashback|charge|balance|discount|reward|tip)s?\b"
    lines = text.splitlines()

    def add(value, score):
        paise = int(Decimal(value.replace(",", "")) * 100)
        if 0 < paise <= 10_000_000_000:
            scored[paise] = max(score, scored.get(paise, 0))

    # A labeled total takes precedence over fees and other nearby currency figures.
    for match in re.finditer(rf"\b{LABEL}\b[ \t:=-]*(?:\n\s*)?(?:{CURRENCY}\s*)?{MONEY}", text, re.I):
        add(match[1], 100)
    for match in re.finditer(rf"(?:{CURRENCY}\s*{MONEY}|{MONEY}\s*\bINR\b)", text, re.I):
        line = text[text.rfind("\n", 0, match.start()) + 1:match.start()]
        secondary = re.search(secondary_label, line, re.I)
        add(match[1] or match[2], 30 if secondary else 85)
    for index, line in enumerate(lines):
        # OCR commonly drops the rupee sign or reads it as a currency look-alike.
        decimal_line = re.fullmatch(r"\s*(?:[fF£€$¢?~tTzZ¤%=]|7\s+)?\s*(\d[\d,]*\.\d{2})\s*", line)
        if decimal_line:
            secondary = index > 0 and re.search(secondary_label, lines[index - 1], re.I)
            add(decimal_line[1], 25 if secondary else 60)
        elif re.fullmatch(r"\s*\d{1,3}(?:,\d{2,3})+\s*", line):
            add(line.strip(), 55)
    if not scored:
        for index, line in enumerate(lines):
            if re.fullmatch(r"\d{1,5}", line):
                neighborhood = " ".join(lines[max(index - 3, 0):index] + lines[index + 1:index + 2])
                if re.search(r"\b(?:paid\s+to|sent\s+to|received\s+from|payment\s+successful|completed)\b", neighborhood, re.I):
                    add(line, 40)
    return sorted(scored, key=scored.get, reverse=True)


def payment_date(text):
    patterns = (
        (r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b", ("%Y-%m-%d",)),
        (r"\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b", ("%d-%m-%Y",)),
        (rf"\b\d{{1,2}}(?:st|nd|rd|th)?[ ,\-]+{MONTH}[ ,\-]+\d{{4}}\b", ("%d %B %Y", "%d %b %Y")),
        (rf"\b{MONTH}[ ,\-]+\d{{1,2}}(?:st|nd|rd|th)?[ ,\-]+\d{{4}}\b", ("%B %d %Y", "%b %d %Y")),
    )
    for pattern, formats in patterns:
        for match in re.finditer(pattern, text, re.I):
            value = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", match[0], flags=re.I)
            value = re.sub(r"\bsept\b", "Sep", value, flags=re.I)
            value = value.replace("/", "-")
            if " " in formats[0]:
                value = re.sub(r"[ ,\-]+", " ", value)
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt).date().isoformat()
                except ValueError:
                    continue
    return None


def parse_payment(text):
    clean = unicodedata.normalize("NFKC", text).replace("\u200b", "").replace("−", "-")
    clean = "\n".join(line.strip() for line in clean.splitlines() if line.strip())
    amounts = amounts_from(clean)
    received = re.search(r"\b(?:received\s+from|received\s+by\s+you|(?:amount|money|payment)\s+(?:was\s+)?received|you\s+received|credited\s+to|refund\s+(?:received|credited)|received|credited)\b", clean, re.I)
    sent = re.search(r"\b(?:paid\s+to|sent\s+to|transferred\s+to|debited\s+from|you\s+(?:paid|sent)|payment\s+to|debited)\b", clean, re.I)
    direction = None
    if received and not sent:
        direction = "Income"
    elif sent and not received:
        direction = "Expense"
    else:
        explicit_received = re.search(r"\b(?:received\s+from|you\s+received|refund\s+(?:received|credited))\b", clean, re.I)
        explicit_sent = re.search(r"\b(?:paid\s+to|sent\s+to|you\s+(?:paid|sent))\b", clean, re.I)
        if bool(explicit_received) != bool(explicit_sent):
            direction = "Income" if explicit_received else "Expense"
        elif not received and not sent:
            to_label = re.search(r"^to[ \t]*:", clean, re.I | re.M)
            from_label = re.search(r"^from[ \t]*:", clean, re.I | re.M)
            if bool(to_label) != bool(from_label):
                direction = "Expense" if to_label else "Income"

    name = ""
    parties = {
        "Income": r"\b(?:received\s+from|paid\s+by)|^(?:sender|payer|from)",
        "Expense": r"\b(?:paid\s+to|sent\s+to|payment\s+to|transferred\s+to)|^(?:recipient|beneficiary|payee|merchant|to)",
        None: r"\b(?:received\s+from|paid\s+to|sent\s+to)|^(?:recipient|beneficiary|payee|merchant|sender|to|from)",
    }
    match = re.search(rf"(?:{parties[direction]})\b[ \t:=-]*(?:\n\s*)?([^\n]+)", clean, re.I | re.M)
    if match:
        proposed = re.split(
            r"\s+(?:on\s+\d|at\s+\d|via\b|upi\s+id\b|ref(?:erence)?\b|txn\s+id\b)",
            match[1], maxsplit=1, flags=re.I,
        )[0].strip(" :.-")
        if re.search(r"[A-Za-z@]", proposed) and not re.match(
            rf"(?:{LABEL}|{REF}|bank account|payment status)\b", proposed, re.I
        ):
            name = proposed[:160]

    ref_match = re.search(rf"\b{REF}\b[ .:#=-]*(?:\n\s*)?([A-Z0-9][A-Z0-9 -]{{5,39}})", clean, re.I)
    reference = ""
    if ref_match:
        # Preserve grouped numeric references without grabbing the next line.
        value = ref_match[1].strip()
        candidate = re.sub(r"\s+", "", value) if re.fullmatch(r"[\d ]+", value) else value.split()[0]
        if len(candidate) >= 6 and any(char.isdigit() for char in candidate):
            reference = candidate
    status = "Unknown"
    for label, pattern in (
        ("Failed", r"\b(?:failed|declined|reversed|cancelled|canceled|unsuccessful)\b"),
        ("Pending", r"\b(?:pending|in progress|payment initiated|(?:payment|transaction) (?:is )?processing)\b|^processing$"),
        ("Successful", r"\b(?:success(?:ful(?:ly)?)?|completed|payment sent|payment received)\b|^done$"),
    ):
        if re.search(pattern, clean, re.I | re.M):
            status = label
            break
    app = next((name for name, pattern in APPS.items() if re.search(pattern, clean, re.I)), "Unknown")
    clock = re.search(r"\b(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?(?:\s*[AP]\.?M\.?)?\b", clean, re.I)
    address = r"[a-z0-9][a-z0-9_.-]{1,99}@[a-z][a-z0-9]{1,29}"
    labeled_address = re.search(rf"\b(?:upi\s+(?:id|address)|vpa)\s*[:=-]?\s*({address})\b", clean, re.I)
    unique_addresses = list(dict.fromkeys(re.findall(rf"\b{address}\b", clean, re.I)))
    upi_id = labeled_address[1] if labeled_address else unique_addresses[0] if len(unique_addresses) == 1 else ""
    return {
        "amounts": amounts,
        "amount": amounts[0] if amounts else None,
        "direction": direction,
        "date": payment_date(clean),
        "time": clock[0].strip() if clock else "",
        "merchant": name,
        "reference": reference,
        "upi_id": upi_id,
        "status": status,
        "app": app,
        "text": text,
    }


def read_payment(raw):
    if not raw or len(raw) > 8 * 1024 * 1024:
        raise ValueError("Upload a payment screenshot under 8 MB.")
    try:
        with Image.open(io.BytesIO(raw)) as source:
            if source.width * source.height > 16_000_000:
                raise ValueError("Use an image under 16 megapixels.")
            image = ImageOps.autocontrast(ImageOps.grayscale(ImageOps.exif_transpose(source)))
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Upload a readable PNG, JPEG or WebP image.") from exc
    if image.width < 1200:
        scale = min(2.0, 1200 / image.width, (16_000_000 / (image.width * image.height)) ** 0.5)
        if scale > 1:
            image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    results = []
    for mode, prepared in ((6, image), (11, ImageOps.invert(image) if image.resize((1, 1)).getpixel((0, 0)) < 96 else image)):
        try:
            text = pytesseract.image_to_string(prepared, config=f"--psm {mode}", timeout=12).strip()
        except RuntimeError:
            continue
        if not text:
            continue
        result = parse_payment(text)
        results.append(result)
        if all(result[field] for field in ("amount", "merchant", "date", "direction", "reference")):
            break
    if not results:
        raise ValueError("OCR could not read text from this image. Upload a clearer screenshot or enter it manually.")
    return max(
        results,
        key=lambda result: (
            3 * bool(result["amount"]) + 2 * bool(result["merchant"]) +
            sum(bool(result[key]) for key in ("date", "direction", "reference")) +
            (result["status"] != "Unknown"),
            len(result["text"]),
        ),
    )
