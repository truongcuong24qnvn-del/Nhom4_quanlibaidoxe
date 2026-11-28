# Bảng kiểm thử đề xuất

Nhóm hãy chạy từng ca trên ứng dụng, ghi **kết quả thực tế** rồi điền trạng thái Đạt/Không đạt. Không ghi Đạt trước khi thực sự chạy ca kiểm thử.

| STT | Chức năng | Dữ liệu / thao tác | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---:|---|---|---|---|---|
| 1 | Đăng nhập hợp lệ | `admin` / `123456` | Mở dashboard với quyền quản trị |  |  |
| 2 | Đăng nhập sai | `admin` / mật khẩu sai | Báo lỗi, ứng dụng vẫn mở |  |  |
| 3 | Đăng ký khách hàng | Tên đăng nhập, mật khẩu, họ tên và biển số hợp lệ | Tạo tài khoản customer và liên kết xe trong JSON |  |  |
| 4 | Đổi mật khẩu | Nhập đúng mật khẩu cũ và mật khẩu mới hợp lệ | Lưu mật khẩu mới; đăng nhập mới thành công |  |  |
| 5 | Thêm phương tiện hợp lệ | Biển số `59A1-123.45`, số điện thoại hợp lệ | Thêm xe vào danh sách JSON |  |  |
| 6 | Kiểm tra Regex | Nhập biển số hoặc điện thoại sai định dạng | Hiện thông báo cụ thể, không lưu bản ghi |  |  |
| 7 | Trùng phương tiện | Thêm lại biển số đã tồn tại | Từ chối bản ghi trùng |  |  |
| 8 | Nhận xe | Biển số hợp lệ, còn ô đúng loại | Gán một ô trống, tạo lượt đang gửi |  |  |
| 9 | Ràng buộc bãi đầy | Thử nhận xe khi không còn ô đúng loại | Báo không còn chỗ; không tạo lượt dở dang |  |  |
| 10 | Trả xe / tính phí | Chọn lượt đang gửi và trả xe | Tính phí, đóng lượt, giải phóng ô |  |  |
| 11 | Tìm kiếm | Tìm theo một phần biển số/chủ xe | Danh sách chỉ hiện kết quả phù hợp |  |  |
| 12 | Phản hồi khách hàng | Ghi tên, nhóm, điểm 1-5 và nội dung | Góp ý xuất hiện trong bảng và JSON |  |  |
| 13 | Trả lời phản hồi | Đăng nhập quản trị, chọn góp ý và nhập câu trả lời | Lưu câu trả lời, tên quản trị viên và thời gian |  |  |
| 14 | Xóa phản hồi | Đăng nhập quản trị, chọn góp ý và xác nhận | Xóa đúng góp ý khỏi JSON; hủy thì không xóa |  |  |
| 15 | Báo cáo doanh thu | Chọn khoảng ngày hợp lệ | Hiển thị lượt và tổng VND trong khoảng |  |  |
| 16 | API tỷ giá | Chọn USD/EUR/JPY/SGD, nhấn lấy tỷ giá | Lưu tỷ giá và nguồn; nếu mất mạng báo lỗi dễ hiểu |  |  |
| 17 | Sao lưu / khôi phục | Xuất JSON rồi nhập lại bản sao | Dữ liệu hợp lệ được nạp, dữ liệu hiện tại được sao lưu |  |  |
| 18 | JSON lỗi | Đổi tên file dữ liệu rồi thử khởi động | Báo lỗi rõ ràng, không âm thầm ghi đè dữ liệu cũ |  |  |
| 19 | Theo dõi vị trí xe | Đăng nhập khách hàng mẫu `khachhang` / `123456` | Chỉ hiện xe của khách hàng, vị trí `P01` và trạng thái hiện tại |  |  |
| 20 | Phân tách tài khoản | Đăng nhập bằng tài khoản khách hàng | Không xuất hiện màn hình quản trị, doanh thu hoặc danh sách khách khác |  |  |
| 21 | Đánh giá khách hàng | Đăng nhập khách hàng, gửi nhận xét và chấm sao | Lưu tên tài khoản và chỉ hiển thị đánh giá thuộc khách đó |  |  |
| 22 | Loại bỏ nhân viên | Mở dữ liệu phiên bản cũ có role `staff` | Không thể đăng nhập tài khoản nhân viên cũ; admin và khách hàng vẫn dùng được |  |  |
