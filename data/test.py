import csv

file_path = "1차_최종.csv"
column_name = "대표 메뉴"   # 확인할 컬럼 이름

with open(file_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    empty_rows = []

    for i, row in enumerate(reader, start=2):  # 헤더가 1행이라 데이터는 2행부터
        value = row[column_name]

        if value is None or value.strip() == "":
            empty_rows.append(i)

print("공백인 행:", empty_rows)
print("공백 개수:", len(empty_rows))