# Hợp đồng backend 9432

ticket: YNMPECA-9432
version: 1
environment: testing
flow: Mobile Price Override riêng hoặc Airflow theo expected
cases: manifest của fixture và runbook tương ứng
expected: BA và Dev theo từng fixture
owned_data: ID và marker riêng từng lượt
mcp: mysql_testing, clickhouse_testing
permissions: xác minh từng MCP và quyền job theo nhánh
dry_run: Mobile theo contract 9432, xác nhận riêng với downstream
writes: preview seed, job và cleanup trước khi ghi
verification: đối chiếu kết quả job và history theo ID
cleanup: dọn đúng ID sở hữu, đọc lại sau dọn

Đọc [contract chi tiết](9432.md) và [Airflow](airflow-9432.md) nếu cần chạy DAG. Airflow cần thêm MCP airflow_testing theo flow.
