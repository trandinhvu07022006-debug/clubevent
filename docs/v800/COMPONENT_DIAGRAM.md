# Sơ đồ thành phần

![Thành phần](uml/svg/component.svg)

Mũi tên là hướng gọi. `organization` và `core` không gọi ngược lên module nghiệp vụ phía trên trong các luồng chính; `aiassist` chỉ đọc qua dịch vụ nghiệp vụ. Trách nhiệm từng module: [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md).
