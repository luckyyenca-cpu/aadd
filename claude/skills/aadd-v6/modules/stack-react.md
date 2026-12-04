# stack-react (V6)
Chỉ nạp khi `package.json` của dự án khai báo phụ thuộc `react`. Quy ước sẵn có của dự án thắng các gợi ý dưới đây.

- Theo đúng phiên bản React, bộ build và cách tổ chức thư mục đang có; không đổi bộ build, không thêm thư viện quản lý state khi `useState`/context đủ dùng.
- Component là hàm; state đặt ở nơi thấp nhất còn dùng chung được; dữ liệu suy ra được thì tính lúc render, không lưu thêm state.
- `useEffect` chỉ để đồng bộ với thứ bên ngoài (mạng, timer, DOM); có hàm dọn dẹp; không dùng để chép props vào state.
- Danh sách có `key` ổn định lấy từ dữ liệu, không dùng chỉ số mảng khi danh sách thêm/xoá/sắp xếp được.
- Gọi máy chủ: xử lý đủ đang tải/lỗi/trống, huỷ hoặc bỏ qua kết quả cũ khi người dùng đổi thao tác.
- Không đưa chuỗi từ người dùng vào `dangerouslySetInnerHTML`.
- Test theo hành vi người dùng thấy (bấm, gõ, đọc chữ trên màn hình), dùng bộ test dự án đã có.
