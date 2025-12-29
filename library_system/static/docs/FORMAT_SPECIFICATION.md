# Book Upload Format Specification

This document outlines the supported file formats and their expected structures for uploading book data into the system.

## Supported Formats

The system supports the following file formats for book uploads:

1.  **CSV (Comma Separated Values)**
2.  **JSON (JavaScript Object Notation)**
3.  **XML (Extensible Markup Language)**
4.  **Excel (XLSX/XLS)**

---

## 1. CSV Format

CSV files should contain a header row with specific column names. Each subsequent row represents a single book record.

**Expected Headers:**
*   `accession_number` (Required, String)
*   `title` (Required, String)
*   `authors` (Required, String)
*   `publisher` (Required, String)
*   `year_of_publication` (Required, Integer)
*   `isbn` (Optional, String)
*   `edition` (Optional, String)
*   `pages` (Optional, Integer)
*   `price` (Optional, Decimal)
*   `location` (Optional, String)
*   `is_active` (Optional, Boolean - `TRUE`/`FALSE` or `1`/`0`)

**Example CSV:**

```csv
accession_number,title,authors,publisher,year_of_publication,isbn,edition,pages,price,location,is_active
ACC001,The Great Gatsby,F. Scott Fitzgerald,Scribner,1925,978-0743273565,First,180,10.99,Shelf A1,TRUE
ACC002,1984,George Orwell,Secker & Warburg,1949,978-0451524935,Centennial,328,12.50,Shelf B2,1
ACC003,To Kill a Mockingbird,Harper Lee,J. B. Lippincott & Co.,1960,978-0061120084,50th Anniversary,281,9.75,Shelf C3,TRUE
```

---

## 2. JSON Format

JSON data should be an array of objects, where each object represents a book record. Keys in the objects should correspond to the expected headers.

**Expected Structure:**

```json
[
    {
        "accession_number": "ACC001",
        "title": "The Great Gatsby",
        "authors": "F. Scott Fitzgerald",
        "publisher": "Scribner",
        "year_of_publication": 1925,
        "isbn": "978-0743273565",
        "edition": "First",
        "pages": 180,
        "price": 10.99,
        "location": "Shelf A1",
        "is_active": true
    },
    {
        "accession_number": "ACC002",
        "title": "1984",
        "authors": "George Orwell",
        "publisher": "Secker & Warburg",
        "year_of_publication": 1949,
        "isbn": "978-0451524935",
        "edition": "Centennial",
        "pages": 328,
        "price": 12.50,
        "location": "Shelf B2",
        "is_active": 1
    }
]
```

---

## 3. XML Format

XML data should have a root element (e.g., `<books>`) containing multiple book elements (e.g., `<book>`). Each book element should contain child elements corresponding to the expected headers.

**Expected Structure:**

```xml
<books>
    <book>
        <accession_number>ACC001</accession_number>
        <title>The Great Gatsby</title>
        <authors>F. Scott Fitzgerald</authors>
        <publisher>Scribner</publisher>
        <year_of_publication>1925</year_of_publication>
        <isbn>978-0743273565</isbn>
        <edition>First</edition>
        <pages>180</pages>
        <price>10.99</price>
        <location>Shelf A1</location>
        <is_active>true</is_active>
    </book>
    <book>
        <accession_number>ACC002</accession_number>
        <title>1984</title>
        <authors>George Orwell</authors>
        <publisher>Secker & Warburg</publisher>
        <year_of_publication>1949</year_of_publication>
        <isbn>978-0451524935</isbn>
        <edition>Centennial</edition>
        <pages>328</pages>
        <price>12.50</price>
        <location>Shelf B2</location>
        <is_active>1</is_active>
    </book>
</books>
```

---

## 4. Excel (XLSX/XLS) Format

Excel files should have the first row as the header row, with column names matching the expected headers. Each subsequent row represents a single book record.

**Expected Headers (First Row):**
*   `accession_number` (Required, String)
*   `title` (Required, String)
*   `authors` (Required, String)
*   `publisher` (Required, String)
*   `year_of_publication` (Required, Integer)
*   `isbn` (Optional, String)
*   `edition` (Optional, String)
*   `pages` (Optional, Integer)
*   `price` (Optional, Decimal)
*   `location` (Optional, String)
*   `is_active` (Optional, Boolean - `TRUE`/`FALSE` or `1`/`0`)

**Example Excel Structure:**

| accession_number | title              | authors             | publisher           | year_of_publication | isbn             | edition          | pages | price | location | is_active |
| :--------------- | :----------------- | :------------------ | :------------------ | :------------------ | :--------------- | :--------------- | :---- | :---- | :------- | :-------- |
| ACC001           | The Great Gatsby   | F. Scott Fitzgerald | Scribner            | 1925                | 978-0743273565   | First            | 180   | 10.99 | Shelf A1 | TRUE      |
| ACC002           | 1984               | George Orwell       | Secker & Warburg    | 1949                | 978-0451524935   | Centennial       | 328   | 12.50 | Shelf B2 | 1         |
| ACC003           | To Kill a Mockingbird | Harper Lee          | J. B. Lippincott & Co. | 1960                | 978-0061120084   | 50th Anniversary | 281   | 9.75  | Shelf C3 | TRUE      |

---

## Data Types and Validation

*   **String:** Textual data.
*   **Integer:** Whole numbers.
*   **Decimal:** Numbers with decimal points.
*   **Boolean:** `TRUE`/`FALSE` (case-insensitive) or `1`/`0`. Any other value will be treated as `FALSE`.

**Important Notes:**

*   Column names are case-sensitive.
*   Missing optional fields will be left blank or set to their default values.
*   Invalid data types or missing required fields will result in an error for that specific record, and it will not be imported.
*   For `is_active`, `TRUE` or `1` will set the book as active, while `FALSE`, `0`, or any other value will set it as inactive.