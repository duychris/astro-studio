---
name: phat-hanh-bo-cai
description: "Đích là bộ cài kèm mọi công cụ cho ai cũng dùng được; build và test trên công cụ đã cài trước"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Chốt 2026-12-18: bản phát hành là bộ cài kèm sẵn công cụ ("hướng 2"). Từ v0.1 đến v0.3 thì build và test bằng công cụ đã cài trên máy ("hướng 1").

**Why:** chủ dự án muốn ai cũng dùng được; đóng gói sớm thì làm chậm.

**How to apply:** đường dẫn công cụ chỉ nằm trong `tools.py`. Trước v1.0 phải kiểm giấy phép (`THIRD_PARTY.md`); dự phòng là tải từ nguồn chính thức ở lần chạy đầu.
