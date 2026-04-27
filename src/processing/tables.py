"""Table extraction and row serialization for better retrieval."""

import pandas as pd
from bs4 import BeautifulSoup
from typing import NamedTuple

from src.loaders.confluence import TableData


class TableRow(NamedTuple):
    """A serialized table row ready for indexing."""
    text: str  # Natural language serialization
    metadata: dict  # Source tracking


def process_table(
    table: TableData,
    page_id: str,
    page_title: str,
    page_url: str
) -> list[TableRow]:
    """Process a table into searchable row documents.

    Args:
        table: TableData object with HTML and caption.
        page_id: Source page ID.
        page_title: Source page title.
        page_url: Source page URL.

    Returns:
        List of TableRow objects, one per data row.
    """
    rows = []

    try:
        # Try pandas first - it's robust for well-formed HTML tables
        dfs = pd.read_html(table.html, flavor='lxml')
        if not dfs:
            return rows

        df = dfs[0]  # Take the first table if multiple

        # Convert to list of dicts (each dict is a row)
        row_dicts = df.to_dict('records')

        for row_idx, row_dict in enumerate(row_dicts):
            # Serialize the row to natural language
            serialized = serialize_table_row(row_dict, table.caption)

            # Create metadata
            metadata = {
                "type": "table_row",
                "source_page_id": page_id,
                "page_title": page_title,
                "page_url": page_url,
                "source_table_index": table.index,
                "table_caption": table.caption,
                "row_index": row_idx,
            }

            rows.append(TableRow(text=serialized, metadata=metadata))

    except Exception as e:
        # Fallback to manual parsing if pandas fails
        print(f"      Pandas failed for table {table.index}, trying manual parsing: {e}")
        rows = _parse_table_manually(table, page_id, page_title, page_url)

    return rows


def serialize_table_row(row_dict: dict, table_caption: str = "") -> str:
    """Serialize a table row into natural language.

    Args:
        row_dict: Dictionary mapping column names to values.
        table_caption: Optional table caption to prepend.

    Returns:
        Natural language string.
    """
    parts = []

    # Add table caption context
    if table_caption:
        parts.append(f"From table: {table_caption}.")

    # Serialize each column: value pair
    for column, value in row_dict.items():
        # Skip empty/NaN values
        if pd.isna(value) or value == "" or str(value).strip() == "":
            continue

        # Clean column name (remove extra whitespace, numbers from pandas multi-index)
        column_clean = str(column).strip()

        # Skip unnamed columns or numeric-only column names
        if column_clean.startswith("Unnamed") or column_clean.isdigit():
            # For unnamed columns, just include the value
            parts.append(f"{str(value).strip()}")
        else:
            # Normal column: value format
            parts.append(f"{column_clean}: {str(value).strip()}")

    # Join with periods for natural reading
    return ". ".join(parts) + "."


def _parse_table_manually(
    table: TableData,
    page_id: str,
    page_title: str,
    page_url: str
) -> list[TableRow]:
    """Fallback manual table parsing using BeautifulSoup.

    Args:
        table: TableData object.
        page_id: Source page ID.
        page_title: Source page title.
        page_url: Source page URL.

    Returns:
        List of TableRow objects.
    """
    rows = []
    soup = BeautifulSoup(table.html, "lxml")

    # Find the table
    table_tag = soup.find("table")
    if not table_tag:
        return rows

    # Extract headers
    headers = []
    header_row = table_tag.find("thead")
    if header_row:
        for th in header_row.find_all("th"):
            headers.append(th.get_text(strip=True))

    # If no thead, try first tr
    if not headers:
        first_row = table_tag.find("tr")
        if first_row:
            for th in first_row.find_all(["th", "td"]):
                headers.append(th.get_text(strip=True))

    # Extract data rows
    tbody = table_tag.find("tbody") or table_tag
    data_rows = tbody.find_all("tr")

    # Skip first row if it was used for headers
    if not table_tag.find("thead") and headers:
        data_rows = data_rows[1:]

    for row_idx, tr in enumerate(data_rows):
        cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]

        # Skip empty rows
        if not any(cells):
            continue

        # Build row dict
        row_dict = {}
        for i, cell_value in enumerate(cells):
            if i < len(headers):
                row_dict[headers[i]] = cell_value
            else:
                row_dict[f"Column_{i+1}"] = cell_value

        # Serialize
        serialized = serialize_table_row(row_dict, table.caption)

        # Create metadata
        metadata = {
            "type": "table_row",
            "source_page_id": page_id,
            "page_title": page_title,
            "page_url": page_url,
            "source_table_index": table.index,
            "table_caption": table.caption,
            "row_index": row_idx,
        }

        rows.append(TableRow(text=serialized, metadata=metadata))

    return rows


def process_all_tables(
    tables: list[TableData],
    page_id: str,
    page_title: str,
    page_url: str,
    verbose: bool = True
) -> list[TableRow]:
    """Process all tables from a page.

    Args:
        tables: List of TableData objects from a page.
        page_id: Source page ID.
        page_title: Source page title.
        page_url: Source page URL.
        verbose: Print progress messages.

    Returns:
        List of all TableRow objects from all tables.
    """
    all_rows = []

    if verbose and tables:
        print(f"  Processing {len(tables)} table(s)...")

    for table in tables:
        if verbose:
            print(f"    Table {table.index}: {table.caption}")

        rows = process_table(table, page_id, page_title, page_url)

        if verbose:
            print(f"      ✓ Extracted {len(rows)} rows")

        all_rows.extend(rows)

    return all_rows


def create_table_placeholder(table: TableData) -> str:
    """Create a markdown placeholder for a table.

    Args:
        table: TableData object.

    Returns:
        Markdown placeholder string.
    """
    return f"[Table: see indexed rows for {table.caption}]"
