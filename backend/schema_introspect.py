"""
Schema introspection module.
Builds schema context from the data manifest for LLM prompt construction.
"""

from data_store import data_store

# Known SAP table relationships
SAP_RELATIONSHIPS = [
    {"from": "ekko", "to": "ekpo", "join_on": "ebeln", "description": "Purchase Order header → line items"},
    {"from": "ekko", "to": "lfa1", "join_on": {"left": "lifnr", "right": "lifnr"}, "description": "Purchase Order → Vendor Master"},
    {"from": "ekpo", "to": "eban", "join_on": {"left": ["banfn", "bnfpo"], "right": ["banfn", "bnfpo"]}, "description": "PO line items → Purchase Requisitions"},
    {"from": "ekpo", "to": "ekbe_2", "join_on": {"left": ["ebeln", "ebelp"], "right": ["ebeln", "ebelp"]}, "description": "PO line items → PO History (goods receipt, invoice)"},
    {"from": "ap_bkpf", "to": "ap_bseg", "join_on": {"left": ["belnr", "bukrs", "gjahr"], "right": ["invoice_number", "bukrs", "gjahr"]}, "description": "AP Invoice header → line items"},
    {"from": "ap_bkpf", "to": "ap_bseg_open", "join_on": {"left": ["belnr", "bukrs", "gjahr"], "right": ["invoice_number", "bukrs", "gjahr"]}, "description": "AP Invoice header → open line items"},
    {"from": "ap_rseg", "to": "ekpo", "join_on": {"left": ["ebeln_ekpo", "ebelp_ekpo"], "right": ["ebeln", "ebelp"]}, "description": "Invoice Verification → PO line items"},
    {"from": "ekko", "to": "ap_rseg", "join_on": {"left": "ebeln", "right": "ebeln_ekpo"}, "description": "Purchase Order → Invoice Verification"},
    {"from": "lfa1", "to": "ap_bseg", "join_on": {"left": "lifnr", "right": "supplier_number"}, "description": "Vendor Master → AP Invoice line items"},
    {"from": "lfa1", "to": "ap_bseg_open", "join_on": {"left": "lifnr", "right": "supplier_number"}, "description": "Vendor Master → AP Open Items"},
    {"from": "ekko", "to": "p2p_cdhdr_cdpos", "join_on": {"left": "ebeln", "right": "objectid"}, "description": "Purchase Order → Change Documents"},
    {"from": "ekpo", "to": "vim_head", "join_on": {"left": "ebeln", "right": "ebeln"}, "description": "PO line items → VIM Invoice Master (document header, status, vendor, payment terms)"},
    {"from": "lfa1", "to": "vim_head", "join_on": {"left": "lifnr", "right": "lifnr"}, "description": "Vendor Master → VIM Invoice Master"},
    {"from": "ap_bkpf", "to": "vim_head", "join_on": {"left": ["belnr", "bukrs", "gjahr"], "right": ["belnr", "bukrs", "gjahr"]}, "description": "AP Invoice Header → VIM Invoice Master"},
    {"from": "tcurr", "to": "tcurf", "join_on": {"left": ["kurst", "fcurr", "tcurr", "gdatu"], "right": ["kurst", "fcurr", "tcurr", "gdatu"]}, "description": "Exchange rates → conversion factors"},
]


def build_schema_context() -> str:
    """Build a comprehensive schema description for LLM prompts."""
    if not data_store.manifest:
        return "No data loaded."

    lines = ["# SAP Knowledge Database Schema\n"]
    lines.append("This database contains SAP Procure-to-Pay (P2P) data loaded from Excel files.\n")

    # Table descriptions
    table_descriptions = {
        "ekko": "Purchase Order Headers - Contains PO header data (order dates, vendors, currency, payment terms)",
        "ekpo": "Purchase Order Line Items - Contains PO line item details (materials, quantities, prices, plant)",
        "eban": "Purchase Requisitions - Purchase requisition line items linked to POs",
        "ekbe_2": "PO History (Goods Receipt/Invoice Receipt) - Tracks GR/IR movements for PO items",
        "lfa1": "Vendor Master - Vendor/supplier master data (name, country, creation date)",
        "ap_bkpf": "AP Invoice Headers - Accounting document headers for AP invoices",
        "ap_bseg": "AP Invoice Line Items - Accounting document line items with payment terms and values",
        "ap_bseg_open": "AP Open Items - Currently open/unpaid AP line items",
        "ap_rseg": "Invoice Verification - Links invoices to PO items for 3-way matching",
        "p2p_cdhdr_cdpos": "Change Documents - Tracks field-level changes on SAP objects (POs, vendors etc.)",
        "vim_head": "VIM Invoice Master - Vendor Invoice Management document headers (status, vendor, PO link, payment terms, currency, scan/index/archive dates)",
        "tcurr": "Exchange Rates - Currency exchange rate table",
        "tcurf": "Exchange Rate Factors - Conversion factors for exchange rates",
        "tcurx": "Currency Decimals - Number of decimal places per currency",
        "ar_ageing_sheet1_1": "AR Ageing - Accounts Receivable aging summary",
    }

    lines.append("## Tables\n")
    for table_name, info in data_store.manifest.items():
        desc = table_descriptions.get(table_name, f"Data from {info.get('source_file', 'unknown')}")
        lines.append(f"### {table_name} ({info['row_count']} rows)")
        lines.append(f"Description: {desc}")
        lines.append(f"Source: {info.get('source_file', 'N/A')}")
        lines.append("Columns:")
        for col in info["columns"]:
            samples = ", ".join(col["sample_values"][:3]) if col["sample_values"] else "N/A"
            lines.append(f"  - {col['name']} ({col['type']}) — samples: {samples}")
        lines.append("")

    # Relationships
    lines.append("## Table Relationships\n")
    for rel in SAP_RELATIONSHIPS:
        from_t = rel["from"]
        to_t = rel["to"]
        if from_t in data_store.manifest and to_t in data_store.manifest:
            join = rel["join_on"]
            if isinstance(join, str):
                join_str = f"ON {from_t}.{join} = {to_t}.{join}"
            elif isinstance(join, dict):
                left = join["left"]
                right = join["right"]
                if isinstance(left, list):
                    pairs = [f"{from_t}.{l} = {to_t}.{r}" for l, r in zip(left, right)]
                    join_str = "ON " + " AND ".join(pairs)
                else:
                    join_str = f"ON {from_t}.{left} = {to_t}.{right}"
            lines.append(f"- {from_t} → {to_t}: {rel['description']} ({join_str})")
    lines.append("")

    return "\n".join(lines)


def get_relationships_for_tables(tables: list[str]) -> list[dict]:
    """Get relevant relationships for a set of tables."""
    relevant = []
    for rel in SAP_RELATIONSHIPS:
        if rel["from"] in tables or rel["to"] in tables:
            if rel["from"] in data_store.manifest and rel["to"] in data_store.manifest:
                relevant.append(rel)
    return relevant


def get_table_count() -> int:
    return len(data_store.manifest)


def get_relationship_count() -> int:
    count = 0
    for rel in SAP_RELATIONSHIPS:
        if rel["from"] in data_store.manifest and rel["to"] in data_store.manifest:
            count += 1
    return count