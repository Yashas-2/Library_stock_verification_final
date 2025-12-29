import pandas as pd
import os

file_path = r'library_system\media\uploads\books\Accession_Report_14.xlsx'
df_check = pd.read_excel(file_path, header=None, nrows=10)

print("First 10 rows (no header):")
print(df_check)
print("\n" + "="*80 + "\n")

header_row = None
for idx, row in df_check.iterrows():
    # Check if the first column is exactly "Accn No" (the actual header)
    first_val = str(row.iloc[0]).strip().lower() if pd.notna(row.iloc[0]) else ''
    if first_val == 'accn no':
        header_row = idx
        print(f'Found header row at index {idx}')
        print(f'Header row content: {row.to_list()}')
        break

if header_row is not None:
    df = pd.read_excel(file_path, header=header_row)
    print(f'\nColumns: {list(df.columns)}')
    print(f'Total records: {len(df)}')
    print(f'\nFirst 3 rows:')
    print(df.head(3))
    print(f"\nFirst row accession: {df.iloc[0].get('Accn No', 'NOT FOUND')}")
    print(f"First row title: {df.iloc[0].get('Title', 'NOT FOUND')}")
else:
    print("No custom header row found!")
