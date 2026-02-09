#!/usr/bin/env python3
import csv
import json
import os
import re
import hashlib
from collections import defaultdict
from datetime import datetime, timezone

INPUT_DIR = "/Users/tolulope/Documents/Risk site"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
PUBLIC_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "data")

REQUIRED_EXTENSIONS = {".xlsx", ".xls", ".pdf", ".pptx"}

try:
  import pandas as pd
except Exception:  # pragma: no cover
  pd = None

try:
  import pdfplumber
except Exception:  # pragma: no cover
  pdfplumber = None

try:
  import camelot
except Exception:  # pragma: no cover
  camelot = None

try:
  from pptx import Presentation
except Exception:  # pragma: no cover
  Presentation = None

FIELD_KEYWORDS = {
  "title": ["risk", "name", "title", "threat"],
  "category": ["category", "domain", "type", "area"],
  "subcategory": ["subcategory", "sub category", "sub-category"],
  "description": ["description", "detail", "summary", "narrative"],
  "likelihood": ["likelihood", "probability", "chance"],
  "impact": ["impact", "severity", "consequence"],
  "mitigations": ["mitigation", "treatment", "response"],
  "controls": ["control", "safeguard"],
  "detection": ["detect", "monitor"],
  "testing": ["test", "validation", "assurance"],
  "residual_risk": ["residual"],
  "owner": ["owner", "responsible"],
  "status": ["status", "state"],
  "tags": ["tag", "taxonomy", "harm"]
}

CONTROLLED_CATEGORIES = [
  "Data",
  "Model",
  "Infrastructure",
  "Process",
  "Societal/Legal",
  "Governance"
]

CONTROLLED_SUBCATEGORIES = [
  "Privacy",
  "Security",
  "Robustness",
  "Fairness",
  "Transparency",
  "Safety",
  "Misuse",
  "Compliance",
  "Accountability"
]

SEVERITY_MAP = {
  "low": 1,
  "medium": 2,
  "high": 3,
  "critical": 4
}

STOPWORDS = {
  "the", "and", "or", "to", "of", "a", "an", "for", "with", "without", "in", "on",
  "by", "from", "is", "are", "be", "as", "at", "this", "that", "these", "those",
  "it", "its", "their", "they", "we", "our", "you", "your", "into", "over", "under",
  "within", "across", "using", "use", "used", "can", "may", "will", "shall"
}

NOISE_PATTERNS = [
  r"non-applicable rating",
  r"likelihood is defined as",
  r"impact is defined as",
  r"rating is used when",
  r"methodology",
  r"scoring criteria",
  r"rating definitions",
  r"risk matrix",
  r"framework category",
  r"category description",
  r"guidance:",
  r"definition:",
  r"purpose:",
  r"scope:",
  r"overview",
  r"nist",
  r"microsoft",
  r"this category",
  r"this domain",
  r"this pillar"
]

CATEGORY_KEYWORDS = {
  "Data": ["data", "dataset", "training data", "pii", "personal data", "privacy", "consent"],
  "Model": ["model", "ml", "llm", "training", "inference", "weights"],
  "Infrastructure": ["system", "infrastructure", "deployment", "api", "pipeline", "cloud", "server", "network"],
  "Process": ["process", "review", "lifecycle", "documentation", "testing", "validation", "workflow"],
  "Societal/Legal": ["legal", "regulatory", "law", "rights", "discrimination", "societal", "public"],
  "Governance": ["governance", "policy", "oversight", "ethics", "accountability", "compliance"]
}

SUBCATEGORY_KEYWORDS = {
  "Privacy": ["privacy", "personal data", "pii", "anonym", "data protection", "confidential"],
  "Security": ["attack", "breach", "exfiltration", "vulnerability", "injection", "exploit"],
  "Robustness": ["adversarial", "drift", "robust", "reliability", "stability"],
  "Fairness": ["bias", "discrimin", "fairness", "equity"],
  "Transparency": ["explain", "interpret", "transparency", "traceability"],
  "Safety": ["harm", "unsafe", "toxicity", "self-harm", "safety"],
  "Misuse": ["misuse", "abuse", "malicious", "fraud", "phishing"],
  "Compliance": ["compliance", "regulation", "audit", "gdpr", "law"],
  "Accountability": ["accountability", "governance", "responsibility", "oversight"]
}

MITIGATION_TYPE_KEYWORDS = {
  "Preventive": ["prevent", "minimiz", "avoid", "harden", "secure", "encrypt", "access control", "limit"],
  "Detective": ["detect", "monitor", "audit", "log", "alert", "assess", "review", "test"],
  "Corrective": ["respond", "recover", "remediate", "rollback", "patch", "disable", "contain"]
}

STATUS_KEYWORDS = ["planned", "in progress", "implemented"]

ACTION_VERBS = [
  "implement", "establish", "deploy", "monitor", "review", "assess",
  "audit", "test", "validate", "document", "train", "limit", "restrict",
  "encrypt", "anonymize", "remove", "disable", "respond"
]


def slugify(text):
  text = re.sub(r"[^a-zA-Z0-9]+", "-", text or "").strip("-").lower()
  return text or "risk"


def hash_id(*parts):
  h = hashlib.sha1()
  for part in parts:
    h.update((part or "").encode("utf-8"))
  return h.hexdigest()[:10]


def normalize_text(value):
  if value is None:
    return ""
  return str(value).strip()


def normalize_list(value):
  if value is None:
    return []
  if isinstance(value, list):
    return [normalize_text(v) for v in value if normalize_text(v)]
  text = normalize_text(value)
  if not text:
    return []
  parts = re.split(r"[;\n,]|\s\-\s", text)
  return [p.strip() for p in parts if p.strip()]


def normalize_sentence(text):
  text = normalize_text(text)
  if not text:
    return ""
  if not text.endswith("."):
    text += "."
  return text


def infer_severity(likelihood, impact):
  def score(val):
    if val is None:
      return None
    if isinstance(val, (int, float)):
      return float(val)
    text = str(val).strip().lower()
    if text in SEVERITY_MAP:
      return SEVERITY_MAP[text]
    numbers = re.findall(r"\d+(?:\.\d+)?", text)
    return float(numbers[0]) if numbers else None

  l_score = score(likelihood)
  i_score = score(impact)
  if l_score is None or i_score is None:
    return None
  total = (l_score + i_score) / 2
  if total >= 3.5:
    return "Critical"
  if total >= 2.5:
    return "High"
  if total >= 1.5:
    return "Medium"
  return "Low"


def match_field(column_name):
  name = normalize_text(column_name).lower()
  for field, keywords in FIELD_KEYWORDS.items():
    for keyword in keywords:
      if keyword in name:
        return field
  return None


def build_raw_risk(base, source_doc, source_location, confidence):
  title = normalize_text(base.get("title"))
  if not title:
    title = normalize_text(base.get("description"))
  if not title:
    return None

  likelihood = base.get("likelihood")
  impact = base.get("impact")
  severity = base.get("severity") or infer_severity(likelihood, impact)

  risk = {
    "id": f"{slugify(title)}-{hash_id(title, source_doc, source_location)}",
    "title": title,
    "category": normalize_text(base.get("category")) or None,
    "subcategory": normalize_text(base.get("subcategory")) or None,
    "description": normalize_text(base.get("description")),
    "likelihood": normalize_text(likelihood) or None,
    "impact": normalize_text(impact) or None,
    "severity": severity,
    "mitigations": normalize_list(base.get("mitigations")),
    "controls": normalize_list(base.get("controls")),
    "detection": normalize_list(base.get("detection")),
    "testing": normalize_list(base.get("testing")),
    "residual_risk": normalize_text(base.get("residual_risk")) or None,
    "owner": normalize_text(base.get("owner")) or None,
    "status": normalize_text(base.get("status")) or None,
    "tags": normalize_list(base.get("tags")),
    "source": {
      "document": source_doc,
      "location": source_location,
      "confidence": confidence
    },
    "raw_fields": base.get("raw_fields", {})
  }
  return risk


def extract_from_dataframe(df, document, sheet_name):
  risks = []
  if df is None or df.empty:
    return risks

  column_map = {}
  for col in df.columns:
    field = match_field(col)
    if field:
      column_map[col] = field

  for idx, row in df.iterrows():
    base = {"raw_fields": {}}
    confidence = 0.3
    for col, value in row.items():
      field = column_map.get(col)
      if field:
        if field in ["mitigations", "controls", "detection", "testing", "tags"]:
          existing = base.get(field, [])
          base[field] = existing + normalize_list(value)
        elif field == "title":
          base[field] = value
          confidence = max(confidence, 0.9)
        elif field == "description":
          base[field] = value
          confidence = max(confidence, 0.9)
        else:
          base[field] = value
          confidence = max(confidence, 0.9)
      else:
        if normalize_text(value):
          base["raw_fields"][normalize_text(col)] = normalize_text(value)

    risk = build_raw_risk(base, document, f"{sheet_name} row {idx + 2}", confidence)
    if risk:
      risks.append(risk)
  return risks


def parse_xlsx(path):
  if pd is None:
    return [], ["pandas not installed"]
  risks = []
  errors = []
  try:
    xls = pd.ExcelFile(path)
  except Exception as exc:
    return [], [str(exc)]

  for sheet in xls.sheet_names:
    try:
      df = xls.parse(sheet)
      risks.extend(extract_from_dataframe(df, os.path.basename(path), sheet))
    except Exception as exc:
      errors.append(f"{sheet}: {exc}")
  return risks, errors


def extract_taxonomy_terms(text):
  terms = []
  for line in text.splitlines():
    cleaned = line.strip("-•* \t\r\n")
    if 2 <= len(cleaned.split()) <= 8 and cleaned and cleaned[0].isalpha():
      if cleaned.lower().startswith("section"):
        continue
      terms.append(cleaned)
  return terms


def parse_pdf(path, taxonomy_terms):
  risks = []
  errors = []
  if pdfplumber is None:
    return risks, ["pdfplumber not installed"]

  try:
    with pdfplumber.open(path) as pdf:
      for page_index, page in enumerate(pdf.pages, start=1):
        text = page.extract_text() or ""
        if not text:
          continue
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for idx, line in enumerate(lines):
          if re.search(r"\b(risk|threat|harm)\b", line, re.IGNORECASE) and len(line) < 120:
            description = " ".join(lines[idx + 1: idx + 5])
            base = {
              "title": line,
              "description": description,
              "tags": []
            }
            for term in taxonomy_terms:
              if term.lower() in description.lower():
                base["tags"].append(term)
            risk = build_raw_risk(base, os.path.basename(path), f"page {page_index}", 0.6)
            if risk:
              risks.append(risk)
  except Exception as exc:
    errors.append(str(exc))

  if camelot is not None:
    try:
      tables = camelot.read_pdf(path, pages='1-end')
      for table_index, table in enumerate(tables):
        df = table.df
        risks.extend(extract_from_dataframe(df, os.path.basename(path), f"table {table_index + 1}"))
    except Exception:
      pass

  return risks, errors


def parse_pptx(path):
  if Presentation is None:
    return [], ["python-pptx not installed"]
  risks = []
  errors = []
  try:
    pres = Presentation(path)
  except Exception as exc:
    return [], [str(exc)]

  for slide_index, slide in enumerate(pres.slides, start=1):
    text_runs = []
    for shape in slide.shapes:
      if hasattr(shape, "text"):
        text_runs.append(shape.text)
    full_text = "\n".join(text_runs)
    for line in full_text.splitlines():
      if re.search(r"\b(mitigation|control|safeguard)\b", line, re.IGNORECASE):
        base = {
          "title": line.strip()[:120],
          "description": line.strip(),
          "mitigations": [line.strip()],
          "controls": [],
          "tags": ["mapping-template"]
        }
        risk = build_raw_risk(base, os.path.basename(path), f"slide {slide_index}", 0.3)
        if risk:
          risks.append(risk)
  return risks, errors


def load_files(input_dir):
  files = []
  for name in os.listdir(input_dir):
    ext = os.path.splitext(name)[1].lower()
    if ext in REQUIRED_EXTENSIONS:
      files.append(os.path.join(input_dir, name))
  return sorted(files)


def has_noise(text):
  if not text:
    return False
  lower = text.lower()
  for pattern in NOISE_PATTERNS:
    if re.search(pattern, lower):
      return True
  return False


def is_nan_text(value):
  return str(value).strip().lower() in {"nan", "none", "null"}


def is_framework_text(text):
  if not text:
    return False
  lower = text.lower()
  if len(lower) < 220:
    return False
  if any(token in lower for token in ["framework", "category", "domain", "pillar", "guidance"]):
    risk_verbs = ["attack", "expose", "exploit", "leak", "manipulate", "poison", "breach", "fail"]
    if not any(verb in lower for verb in risk_verbs):
      return True
  return False

def normalize_title(title):
  title = normalize_text(title)
  if not title:
    return title
  title = re.sub(r"\s+", " ", title)
  return title


def expand_broad_title(title):
  lower = title.lower()
  if "vulnerabilities and attacks" in lower:
    return f"Attackers exploit vulnerabilities in AI system interfaces to exfiltrate data or alter behavior."
  if lower.startswith("ai system security"):
    return f"Attackers exploit weaknesses in AI system security controls to access or manipulate system behavior."
  return None


def split_into_child_titles(title):
  if not title:
    return []
  if " and " not in title and "," not in title and ";" not in title:
    return []
  parts = re.split(r";|,| and ", title)
  cleaned = [p.strip() for p in parts if p.strip()]
  if len(cleaned) <= 1:
    return []
  if len(cleaned) > 4:
    return []
  return cleaned


def enrich_description(description, title):
  description = normalize_text(description)
  if description and len(description.split(".")) >= 2:
    return description
  if description:
    return normalize_sentence(description)
  return normalize_sentence(f"{title} can lead to operational, legal, or reputational harm if not mitigated")


def parse_controls(text_items):
  controls = []
  for text in text_items:
    cleaned = normalize_text(text)
    if not cleaned:
      continue
    if len(cleaned.split()) < 3:
      continue
    if has_noise(cleaned):
      continue
    if not any(verb in cleaned.lower() for verb in ACTION_VERBS):
      continue
    control = {
      "name": cleaned,
      "type": infer_control_type(cleaned),
      "owner": infer_owner(cleaned),
      "status": infer_status(cleaned)
    }
    controls.append(control)
  return controls


def infer_control_type(text):
  lower = text.lower()
  for ctype, keywords in MITIGATION_TYPE_KEYWORDS.items():
    for keyword in keywords:
      if keyword in lower:
        return ctype
  return "Preventive"


def infer_owner(text):
  match = re.search(r"owner\s*:\s*([A-Za-z\s]+)", text, re.IGNORECASE)
  if match:
    return match.group(1).strip()
  return None


def infer_status(text):
  lower = text.lower()
  for status in STATUS_KEYWORDS:
    if status in lower:
      return status.title() if status != "in progress" else "In progress"
  return None


def map_taxonomy(title, description, tags):
  text = " ".join([title or "", description or "", " ".join(tags or [])]).lower()
  category_scores = {}
  for category, keywords in CATEGORY_KEYWORDS.items():
    score = sum(1 for kw in keywords if kw in text)
    if score:
      category_scores[category] = score
  category = max(category_scores, key=category_scores.get) if category_scores else "Process"

  sub_scores = {}
  for sub, keywords in SUBCATEGORY_KEYWORDS.items():
    score = sum(1 for kw in keywords if kw in text)
    if score:
      sub_scores[sub] = score
  if not sub_scores:
    subcategories = ["Accountability"]
  else:
    ranked = sorted(sub_scores.items(), key=lambda x: (-x[1], x[0]))
    subcategories = [sub for sub, _ in ranked[:3]]
  return category, subcategories


def tokenize(text):
  words = re.findall(r"[a-z0-9]+", (text or "").lower())
  return {w for w in words if w not in STOPWORDS and len(w) > 2}


def similarity(a, b):
  if not a or not b:
    return 0.0
  inter = len(a & b)
  union = len(a | b)
  return inter / union if union else 0.0


def cluster_risks(risks):
  clusters = []
  for risk in sorted(risks, key=lambda r: r.get("confidence", 0), reverse=True):
    title_tokens = tokenize(risk.get("title"))
    desc_tokens = tokenize(risk.get("description"))
    placed = False
    for cluster in clusters:
      rep = cluster[0]
      rep_title = tokenize(rep.get("title"))
      rep_desc = tokenize(rep.get("description"))
      title_sim = similarity(title_tokens, rep_title)
      desc_sim = similarity(desc_tokens, rep_desc)
      if title_sim >= 0.7 or (title_sim >= 0.5 and desc_sim >= 0.45):
        cluster.append(risk)
        placed = True
        break
    if not placed:
      clusters.append([risk])
  return clusters


def normalize_raw_risk(raw):
  title = normalize_title(raw.get("title"))
  description = normalize_text(raw.get("description"))
  if is_nan_text(title) or is_nan_text(description):
    return []
  if has_noise(title) or has_noise(description):
    return []
  if is_framework_text(description):
    return []

  expanded = []
  rewritten = expand_broad_title(title)
  if rewritten:
    expanded.append((rewritten, description))
  else:
    children = split_into_child_titles(title)
    if children:
      for child in children:
        expanded.append((child, description))
    else:
      expanded.append((title, description))

  cleaned = []
  for item_title, item_desc in expanded:
    item_desc = enrich_description(item_desc, item_title)
    category, subcategories = map_taxonomy(item_title, item_desc, raw.get("tags"))

    controls_text = []
    controls_text.extend(raw.get("mitigations") or [])
    controls_text.extend(raw.get("controls") or [])
    controls_text.extend(raw.get("detection") or [])
    controls_text.extend(raw.get("testing") or [])

    if "guidance:" in item_desc.lower():
      guidance_lines = [ln.strip("-• ") for ln in item_desc.split("\n") if "guidance" not in ln.lower()]
      controls_text.extend(guidance_lines)

    mitigations = parse_controls(controls_text)

    cleaned.append({
      "title": item_title,
      "category": category,
      "subcategories": subcategories,
      "description": item_desc,
      "likelihood": raw.get("likelihood") if raw.get("likelihood") in ["Low", "Medium", "High"] else None,
      "impact": raw.get("impact") if raw.get("impact") in ["Low", "Medium", "High"] else None,
      "severity": raw.get("severity") or infer_severity(raw.get("likelihood"), raw.get("impact")),
      "mitigations": mitigations,
      "source_refs": [raw.get("source")],
      "confidence": raw.get("source", {}).get("confidence", 0.3),
      "raw_fields": raw.get("raw_fields", {})
    })
  return cleaned


def assign_risk_ids(risks):
  sorted_risks = sorted(
    risks,
    key=lambda r: (
      r.get("category") or "",
      ",".join(r.get("subcategories") or []),
      r.get("title") or ""
    )
  )
  for idx, risk in enumerate(sorted_risks, start=1):
    risk["risk_id"] = f"AI-R-{idx:03d}"
  return sorted_risks


def reduce_to_canonical(risks, target_max=300):
  clusters = cluster_risks(risks)
  canonical = []
  for cluster_id, cluster in enumerate(clusters, start=1):
    cluster_sorted = sorted(
      cluster,
      key=lambda r: (r.get("confidence", 0), len(r.get("mitigations") or [])),
      reverse=True
    )
    best = cluster_sorted[0]
    best["cluster_id"] = cluster_id
    canonical.append(best)

  canonical_sorted = sorted(
    canonical,
    key=lambda r: (r.get("confidence", 0), len(r.get("mitigations") or [])),
    reverse=True
  )
  if len(canonical_sorted) > target_max:
    canonical_sorted = canonical_sorted[:target_max]

  return canonical_sorted


def write_review_csv(path, risks):
  with open(path, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["risk_id", "title", "category", "subcategories", "description", "confidence", "source_refs", "cluster_id"])
    for risk in risks:
      writer.writerow([
        risk.get("risk_id"),
        risk.get("title"),
        risk.get("category"),
        "; ".join(risk.get("subcategories") or []),
        risk.get("description"),
        risk.get("confidence"),
        json.dumps(risk.get("source_refs", [])),
        risk.get("cluster_id")
      ])


def main():
  os.makedirs(OUTPUT_DIR, exist_ok=True)
  os.makedirs(PUBLIC_DATA_DIR, exist_ok=True)

  files = load_files(INPUT_DIR)
  if not files:
    print("No source files found.")
    return

  taxonomy_terms = []
  for path in files:
    if "taxonomy" in os.path.basename(path).lower() and pdfplumber is not None:
      try:
        with pdfplumber.open(path) as pdf:
          text = "\n".join([page.extract_text() or "" for page in pdf.pages])
          taxonomy_terms.extend(extract_taxonomy_terms(text))
      except Exception:
        pass
  taxonomy_terms = sorted(set([t for t in taxonomy_terms if len(t) > 3]))

  raw_risks = []
  report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "files": {},
    "errors": [],
    "counts": {"raw": 0, "cleaned": 0, "canonical": 0}
  }

  for path in files:
    ext = os.path.splitext(path)[1].lower()
    doc_name = os.path.basename(path)
    file_risks = []
    errors = []

    if ext in {".xlsx", ".xls"}:
      file_risks, errors = parse_xlsx(path)
    elif ext == ".pdf":
      file_risks, errors = parse_pdf(path, taxonomy_terms)
    elif ext == ".pptx":
      file_risks, errors = parse_pptx(path)

    if file_risks:
      raw_risks.extend(file_risks)

    report["files"][doc_name] = {
      "count": len(file_risks),
      "errors": errors
    }
    report["errors"].extend([f"{doc_name}: {err}" for err in errors])

  report["counts"]["raw"] = len(raw_risks)

  cleaned = []
  for raw in raw_risks:
    cleaned.extend(normalize_raw_risk(raw))

  report["counts"]["cleaned"] = len(cleaned)

  canonical = reduce_to_canonical(cleaned, target_max=300)
  canonical = assign_risk_ids(canonical)
  report["counts"]["canonical"] = len(canonical)

  for risk in canonical:
    risk.pop("confidence", None)

  with open(os.path.join(OUTPUT_DIR, "risks_canonical.json"), "w") as f:
    json.dump(canonical, f, indent=2)

  with open(os.path.join(PUBLIC_DATA_DIR, "risks.json"), "w") as f:
    json.dump(canonical, f, indent=2)

  with open(os.path.join(OUTPUT_DIR, "risks_review.csv"), "w") as f:
    pass
  write_review_csv(os.path.join(OUTPUT_DIR, "risks_review.csv"), canonical)

  with open(os.path.join(OUTPUT_DIR, "ingestion_report.json"), "w") as f:
    json.dump(report, f, indent=2)

  print(f"Generated {len(canonical)} canonical risks from {len(raw_risks)} raw records.")


if __name__ == "__main__":
  main()
