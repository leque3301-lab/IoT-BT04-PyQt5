"""
Bài tập 04 - Giao diện điều khiển (ON - OFF) 4 thiết bị bằng Python và PyQt5

Căn phòng được vẽ bằng QPainter. Bật / tắt bằng công tắc bên dưới,
hoặc bấm thẳng vào đồ vật trong phòng.

Cài thư viện : python -m pip install PyQt5
Chạy         : python NguyenThiLeQue_BT04.py

Số liệu cảm biến là MÔ PHỎNG (xem lớp CamBienMoPhong).
"""

import math
import random
import sys
from collections import deque

from PyQt5.QtCore import QDate, QPointF, QRect, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PyQt5.QtWidgets import QAbstractButton, QApplication, QPushButton, QWidget

# ----- Phần cần sửa cho đúng với bạn -----
SINH_VIEN = "Nguyễn Thị Lệ Quế"
MSSV = "23161317"

DEN, QUAT, PHUN_SUONG, COI = "Đèn", "Quạt", "Máy phun sương", "Còi báo động"

RONG, CAO, CAO_PHONG = 1080, 700, 470  # kích thước cửa sổ và phần căn phòng
NEN_DUOI, CHU_MO, CAM = "#0f2e29", "#a9c4bc", "#ffb347"

# Vùng bấm được của từng đồ vật trong phòng
VUNG_BAM = {
    DEN: QRect(445, 0, 130, 185),
    QUAT: QRect(835, 135, 165, 310),
    PHUN_SUONG: QRect(650, 215, 90, 90),
    COI: QRect(1000, 60, 64, 80),
}


def viet(ve, o, chu, co, mau, dam=False, can=Qt.AlignLeft | Qt.AlignVCenter):
    """Viết chữ cỡ co (pixel) vào ô o."""
    phong_chu = ve.font()
    phong_chu.setPixelSize(co)
    phong_chu.setBold(dam)
    ve.setFont(phong_chu)
    ve.setPen(QColor(mau))
    ve.drawText(QRectF(*o), can, chu)


def to_mau(ve, mau, vien=None, day=1.0):
    """Chọn màu tô và màu viền cho các hình vẽ tiếp theo."""
    ve.setBrush(QColor(mau) if mau else Qt.NoBrush)
    ve.setPen(QPen(QColor(vien), day) if vien else Qt.NoPen)


class CamBienMoPhong:
    """Số liệu giả lập, có phản ứng theo thiết bị: bật quạt thì mát hơn,
    bật máy phun sương thì ẩm hơn. Có cảm biến thật thì viết lại hàm doc()."""

    def __init__(self):
        self.nhiet_do, self.do_am, self.gas = 30.0, 62.0, 240.0

    def doc(self, quat_bat, phun_suong_bat):
        # Mỗi giây giá trị đi 1/40 quãng đường còn lại tới đích, cộng chút nhiễu
        def tien_toi(gia_tri, dich, nhieu):
            return gia_tri + (dich - gia_tri) / 40 + random.uniform(-nhieu, nhieu)

        self.nhiet_do = tien_toi(self.nhiet_do, 27 if quat_bat else 35, 0.12)
        self.do_am = tien_toi(self.do_am, 75 if phun_suong_bat else 50, 0.4)
        self.gas = tien_toi(self.gas, 240, 5)
        return self.nhiet_do, self.do_am, self.gas


class CongTac(QAbstractButton):
    """Công tắc điện bập bênh: ON lún nửa trên, OFF lún nửa dưới."""

    def __init__(self, ten, cha):
        super().__init__(cha)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(f"Công tắc {ten}")
        self.resize(92, 112)

    def paintEvent(self, _):
        bat = self.isChecked()
        ve = QPainter(self)
        ve.setRenderHint(QPainter.Antialiasing)
        # Mặt nhựa và 2 con vít
        to_mau(ve, "#eef0ea", CAM if self.hasFocus() else None, 3)
        ve.drawRoundedRect(QRectF(2, 2, 88, 108), 7, 7)
        to_mau(ve, "#b9beb6")
        ve.drawEllipse(QPointF(46, 10), 2.5, 2.5)
        ve.drawEllipse(QPointF(46, 102), 2.5, 2.5)
        # Phím bập bênh: nửa đang lún thì tối, nửa đang nhô lên thì sáng
        to_mau(ve, "#8f968d")
        ve.drawRoundedRect(QRectF(22, 19, 48, 74), 4, 4)
        to_mau(ve, "#cdd2ca" if bat else "#ffffff")
        ve.drawRect(QRectF(24, 21, 44, 35))
        to_mau(ve, "#ffffff" if bat else "#cdd2ca")
        ve.drawRect(QRectF(24, 56, 44, 35))
        giua = Qt.AlignCenter
        viet(ve, (24, 21, 44, 35), "ON", 13, "#1c2b27" if bat else "#7c857d", bat, giua)
        viet(ve, (24, 56, 44, 35), "OFF", 13, "#7c857d" if bat else "#1c2b27", not bat, giua)
        # Đèn báo
        to_mau(ve, "#e8421c" if bat else "#c3c8c0")
        ve.drawEllipse(QPointF(80, 56), 3.5, 3.5)


class DongHoDo(QWidget):
    """Số đo hiện tại và đường ghi 60 giây gần nhất."""

    def __init__(self, ten, don_vi, so_le, khoang, nguong, loi_nhac, bao_khi_cao, cha):
        super().__init__(cha)
        self.ten, self.don_vi, self.so_le = ten, don_vi, so_le
        self.thap_nhat, self.cao_nhat = khoang
        self.nguong, self.loi_nhac, self.bao_khi_cao = nguong, loi_nhac, bao_khi_cao
        self.du_lieu = deque(maxlen=60)
        self.vuot = False
        self.resize(172, 200)

    def cap_nhat(self, gia_tri):
        self.du_lieu.append(gia_tri)
        self.vuot = gia_tri > self.nguong if self.bao_khi_cao else gia_tri < self.nguong
        self.update()

    def paintEvent(self, _):
        if not self.du_lieu:
            return
        ve = QPainter(self)
        ve.setRenderHint(QPainter.Antialiasing)
        mau = CAM if self.vuot else "#ffffff"
        so = f"{self.du_lieu[-1]:.{self.so_le}f}".replace(".", ",")
        viet(ve, (0, 0, 172, 20), self.ten, 14, CHU_MO)
        viet(ve, (0, 20, 172, 42), f"{so} {self.don_vi}", 32, mau, True)

        def toa_do_y(v):
            ty_le = (v - self.thap_nhat) / (self.cao_nhat - self.thap_nhat)
            return 164 - min(max(ty_le, 0), 1) * 90

        y_nguong = toa_do_y(self.nguong)
        ve.setPen(QPen(QColor(CAM), 1, Qt.DashLine))
        ve.drawLine(QPointF(0, y_nguong), QPointF(138, y_nguong))
        viet(ve, (142, y_nguong - 8, 30, 16), str(self.nguong), 12, CAM)

        cuoi = len(self.du_lieu) - 1
        cac_diem = [QPointF(134 - (cuoi - i) * 134 / 59, toa_do_y(v))
                    for i, v in enumerate(self.du_lieu)]
        ve.setPen(QPen(QColor(mau), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        ve.setBrush(Qt.NoBrush)
        ve.drawPolyline(QPolygonF(cac_diem))
        to_mau(ve, mau)
        ve.drawEllipse(cac_diem[-1], 3.5, 3.5)
        viet(ve, (0, 176, 172, 18), self.loi_nhac if self.vuot else "60 giây qua",
             13, CAM if self.vuot else CHU_MO)


class CanPhong(QWidget):
    """Vẽ căn phòng và chuyển động của 4 thiết bị."""

    def __init__(self, cha, khi_bam):
        super().__init__(cha)
        self.khi_bam = khi_bam
        self.resize(RONG, CAO_PHONG)
        self.setMouseTracking(True)
        self.bat = dict.fromkeys(VUNG_BAM, False)
        self.do_sang = 0.0      # 0 = tối, 1 = đèn sáng hẳn
        self.goc_quat = 0.0     # góc cánh quạt (độ)
        self.toc_do_quat = 0.0  # độ quay thêm mỗi khung hình
        self.nhip_coi = 0.0
        self.hat_suong = []     # mỗi hạt: [x, y, tốc độ ngang, tuổi]
        self.dong_ho = QTimer(self)
        self.dong_ho.timeout.connect(self.chuyen_dong)

    def dat_thiet_bi(self, ten, bat):
        self.bat[ten] = bat
        self.dong_ho.start(33)  # khoảng 30 khung hình / giây

    # ---------- Chuyển động ----------
    def chuyen_dong(self):
        self.do_sang += (self.bat[DEN] - self.do_sang) * 0.25
        # Quạt tăng tốc và giảm tốc từ từ như thật
        self.toc_do_quat += ((23 if self.bat[QUAT] else 0) - self.toc_do_quat) * 0.05
        self.goc_quat = (self.goc_quat + self.toc_do_quat) % 360
        self.nhip_coi = self.nhip_coi + 0.2 if self.bat[COI] else 0.0
        if self.bat[PHUN_SUONG]:
            self.hat_suong.append([695 + random.uniform(-3, 3), 226, random.uniform(-0.5, 0.5), 0])
        for hat in self.hat_suong:
            hat[0] += hat[2]
            hat[1] -= 1.9
            hat[3] += 1
        self.hat_suong = [hat for hat in self.hat_suong if hat[3] < 60]
        self.update()

        # Mọi thứ đứng yên thì dừng đồng hồ cho nhẹ máy
        dang_dong = (self.bat[QUAT] or self.bat[PHUN_SUONG] or self.bat[COI] or self.hat_suong
                     or self.toc_do_quat > 0.05 or abs(self.bat[DEN] - self.do_sang) > 0.01)
        if not dang_dong:
            self.do_sang, self.toc_do_quat = float(self.bat[DEN]), 0.0
            self.dong_ho.stop()

    # ---------- Chuột ----------
    def vat_tai(self, vi_tri):
        return next((ten for ten, vung in VUNG_BAM.items() if vung.contains(vi_tri)), None)

    def mouseMoveEvent(self, su_kien):
        ten = self.vat_tai(su_kien.pos())
        self.setCursor(Qt.PointingHandCursor if ten else Qt.ArrowCursor)
        self.setToolTip(f"{ten}: bấm để bật / tắt" if ten else "")

    def mousePressEvent(self, su_kien):
        ten = self.vat_tai(su_kien.pos())
        if ten and su_kien.button() == Qt.LeftButton:
            self.khi_bam(ten)

    # ---------- Vẽ ----------
    def paintEvent(self, _):
        ve = QPainter(self)
        ve.setRenderHint(QPainter.Antialiasing)
        self.ve_tuong_va_san(ve)
        self.ve_cua_so(ve)
        self.ve_lich(ve)
        self.ve_do_dac(ve)
        self.ve_quat(ve)
        self.ve_den_va_coi(ve)
        # Đèn tắt thì phủ một lớp tối lên cả phòng
        ve.fillRect(self.rect(), QColor(8, 16, 40, int(165 * (1 - self.do_sang))))
        # Những thứ tự phát sáng thì vẽ sau lớp tối
        self.ve_anh_sang(ve)
        chu = "#143a33" if self.do_sang > 0.5 else "#e6f1ed"
        viet(ve, (36, 22, 380, 32), "Điều khiển và giám sát phòng", 24, chu, True)
        viet(ve, (36, 54, 380, 22), f"{SINH_VIEN} - MSSV: {MSSV}", 15, chu)

    def ve_tuong_va_san(self, ve):
        ve.fillRect(0, 0, RONG, 300, QColor("#93c9b6"))
        ve.fillRect(0, 300, RONG, 100, QColor("#5b9c8a"))
        ve.fillRect(0, 297, RONG, 5, QColor("#3b7364"))
        ve.fillRect(0, 392, RONG, 8, QColor("#3b7364"))
        # Sàn gạch bông
        ve.fillRect(0, 400, RONG, 70, QColor("#d3d8cb"))
        for hang in range(2):
            for cot in range(RONG // 35 + 1):
                x, y = cot * 35, 400 + hang * 35
                to_mau(ve, "#a8412d" if (hang + cot) % 2 else "#2f5a68")
                ve.drawPolygon(QPolygonF([QPointF(x + 17.5, y + 3), QPointF(x + 32, y + 17.5),
                                          QPointF(x + 17.5, y + 32), QPointF(x + 3, y + 17.5)]))
                to_mau(ve, "#d3d8cb")
                ve.drawEllipse(QPointF(x + 17.5, y + 17.5), 4.5, 4.5)

    def ve_cua_so(self, ve):
        # Hai cánh cửa chớp mở sang hai bên
        for x in (36, 246):
            to_mau(ve, "#2c6455", "#1d483d", 2)
            ve.drawRect(QRectF(x, 106, 54, 172))
            ve.setPen(QPen(QColor("#1d483d"), 2))
            for y in range(118, 272, 10):
                ve.drawLine(x + 8, y, x + 46, y)
        to_mau(ve, "#6f4326")
        ve.drawRect(QRectF(92, 102, 152, 180))
        ve.drawRect(QRectF(84, 280, 168, 8))

    def ve_lich(self, ve):
        # Lịch bloc, hiện đúng ngày hôm nay
        ngay = QDate.currentDate()
        thu = "Chủ nhật" if ngay.dayOfWeek() == 7 else f"Thứ {ngay.dayOfWeek() + 1}"
        giua = Qt.AlignCenter
        to_mau(ve, "#b3261e")
        ve.drawRect(QRectF(342, 128, 76, 24))
        to_mau(ve, "#f7f8f4")
        ve.drawRect(QRectF(342, 152, 76, 84))
        viet(ve, (342, 128, 76, 24), f"Tháng {ngay.month()}", 13, "#ffffff", True, giua)
        viet(ve, (342, 154, 76, 54), str(ngay.day()), 42, "#b3261e", True, giua)
        viet(ve, (342, 208, 76, 22), thu, 13, "#1c2b27", False, giua)

    def ve_do_dac(self, ve):
        # Ghế nhựa đỏ
        to_mau(ve, "#c8321f")
        ve.drawPolygon(QPolygonF([QPointF(478, 372), QPointF(542, 372), QPointF(552, 444),
                                  QPointF(540, 444), QPointF(532, 396), QPointF(488, 396),
                                  QPointF(480, 444), QPointF(468, 444)]))
        to_mau(ve, "#df4a34")
        ve.drawRoundedRect(QRectF(472, 362, 76, 12), 4, 4)
        # Tủ gỗ
        to_mau(ve, "#4d2c17")
        ve.drawRect(QRectF(618, 432, 12, 14))
        ve.drawRect(QRectF(760, 432, 12, 14))
        to_mau(ve, "#8a5530")
        ve.drawRect(QRectF(608, 310, 174, 124))
        to_mau(ve, "#6f4326")
        ve.drawRect(QRectF(600, 302, 190, 10))
        to_mau(ve, None, "#5b351d", 2)
        ve.drawRect(QRectF(618, 322, 74, 100))
        ve.drawRect(QRectF(698, 322, 74, 100))
        to_mau(ve, "#d9b45a")
        ve.drawEllipse(QPointF(684, 372), 3.5, 3.5)
        ve.drawEllipse(QPointF(706, 372), 3.5, 3.5)
        # Máy phun sương hình giọt nước
        than = QPainterPath(QPointF(695, 228))
        than.cubicTo(708, 246, 732, 262, 732, 282)
        than.cubicTo(732, 296, 722, 302, 712, 302)
        than.lineTo(678, 302)
        than.cubicTo(668, 302, 658, 296, 658, 282)
        than.cubicTo(658, 262, 682, 246, 695, 228)
        to_mau(ve, "#eff3f4")
        ve.drawPath(than)
        ve.fillRect(QRectF(664, 292, 62, 3), QColor("#b6c3c7"))

    def ve_quat(self, ve):
        tam = QPointF(917, 212)
        to_mau(ve, "#dfe5e6")
        ve.drawRect(QRectF(911, 280, 12, 156))
        ve.drawRoundedRect(QRectF(862, 432, 110, 13), 6, 6)
        ve.drawRoundedRect(QRectF(899, 292, 36, 44), 5, 5)
        to_mau(ve, "#2b6fa3")
        for i in range(3):
            ve.drawEllipse(QPointF(917, 304 + i * 12), 3, 3)
        # Ba cánh quạt, xoay theo goc_quat
        to_mau(ve, QColor(255, 255, 255, 60))
        ve.drawEllipse(tam, 74, 74)
        ve.save()
        ve.translate(tam)
        ve.rotate(self.goc_quat)
        to_mau(ve, "#2b6fa3")
        for _ in range(3):
            canh = QPainterPath(QPointF(0, 0))
            canh.cubicTo(-34, -20, -30, -66, 4, -66)
            canh.cubicTo(30, -64, 24, -26, 0, 0)
            ve.drawPath(canh)
            ve.rotate(120)
        ve.restore()
        # Lồng quạt
        ve.setPen(QPen(QColor(240, 245, 246, 150), 1))
        for i in range(24):
            goc = math.radians(i * 15)
            ve.drawLine(QPointF(tam.x() + 14 * math.cos(goc), tam.y() + 14 * math.sin(goc)),
                        QPointF(tam.x() + 74 * math.cos(goc), tam.y() + 74 * math.sin(goc)))
        to_mau(ve, None, "#f0f5f6", 1.5)
        ve.drawEllipse(tam, 46, 46)
        to_mau(ve, None, "#f0f5f6", 4)
        ve.drawEllipse(tam, 75, 75)
        to_mau(ve, "#f0f5f6")
        ve.drawEllipse(tam, 14, 14)

    def ve_den_va_coi(self, ve):
        # Dây, chụp đèn tráng men và bóng đèn
        ve.setPen(QPen(QColor("#22312d"), 2.5))
        ve.drawLine(510, 0, 510, 98)
        to_mau(ve, "#e9ede6")
        ve.drawEllipse(QPointF(510, 146), 13, 15)
        to_mau(ve, "#1f5146")
        ve.drawRoundedRect(QRectF(500, 94, 20, 16), 3, 3)
        ve.drawPolygon(QPolygonF([QPointF(498, 108), QPointF(522, 108),
                                  QPointF(562, 142), QPointF(458, 142)]))
        # Còi báo động gắn tường
        to_mau(ve, "#2a3532")
        ve.drawRoundedRect(QRectF(1008, 114, 48, 14), 3, 3)
        to_mau(ve, "#a32a1f")
        ve.drawPath(self.chup_coi())

    @staticmethod
    def chup_coi():
        chup = QPainterPath(QPointF(1014, 114))
        chup.lineTo(1014, 96)
        chup.cubicTo(1014, 70, 1050, 70, 1050, 96)
        chup.lineTo(1050, 114)
        chup.closeSubpath()
        return chup

    def ve_anh_sang(self, ve):
        # Chùm sáng tỏa xuống từ chụp đèn, càng xa càng nhạt
        if self.do_sang > 0.01:
            quang = QRadialGradient(QPointF(510, 146), 340)
            quang.setColorAt(0, QColor(255, 232, 150, int(200 * self.do_sang)))
            quang.setColorAt(1, QColor(255, 232, 150, int(35 * self.do_sang)))
            ve.setPen(Qt.NoPen)
            ve.setBrush(quang)
            ve.drawPolygon(QPolygonF([QPointF(458, 142), QPointF(562, 142),
                                      QPointF(770, CAO_PHONG), QPointF(250, CAO_PHONG)]))
            # Nửa dưới của bóng đèn, phần trên bị chụp che
            to_mau(ve, QColor(255, 248, 215, int(255 * self.do_sang)))
            ve.setClipRect(QRectF(490, 142, 40, 30))
            ve.drawEllipse(QPointF(510, 146), 13, 15)
            ve.setClipping(False)

        # Trời đêm ngoài cửa sổ và song sắt
        ve.fillRect(QRectF(100, 110, 136, 164), QColor("#1d2f57"))
        to_mau(ve, "#f1e8c4")
        ve.drawEllipse(QPointF(196, 150), 17, 17)
        for x, y in ((122, 134), (150, 176), (212, 212), (128, 226), (168, 128)):
            ve.drawEllipse(QPointF(x, y), 1.4, 1.4)
        ve.setPen(QPen(QColor("#4a3020"), 3))
        for x in range(123, 236, 23):
            ve.drawLine(x, 110, x, 274)
        ve.drawLine(100, 192, 236, 192)

        # Sương: càng bay lên càng to và nhạt
        ve.setPen(Qt.NoPen)
        for x, y, _, tuoi in self.hat_suong:
            ve.setBrush(QColor(240, 248, 250, int(120 * (1 - tuoi / 60))))
            ve.drawEllipse(QPointF(x, y), 4 + tuoi * 0.3, 4 + tuoi * 0.3)

        # Còi chớp khoảng 1 lần / giây, ánh đỏ hắt ra cả phòng
        if self.bat[COI]:
            manh = (1 - math.cos(self.nhip_coi)) / 2
            to_mau(ve, QColor(255, 60, 35, int(90 + 165 * manh)))
            ve.drawPath(self.chup_coi())
            anh_do = QRadialGradient(QPointF(1032, 95), 620)
            anh_do.setColorAt(0, QColor(255, 50, 30, int(170 * manh)))
            anh_do.setColorAt(1, QColor(255, 50, 30, 0))
            ve.fillRect(self.rect(), anh_do)


class CuaSoChinh(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Điều khiển và giám sát phòng")
        self.setFixedSize(RONG, CAO)
        self.phong = CanPhong(self, lambda ten: self.cong_tac[ten].toggle())

        # 4 công tắc
        self.cong_tac = {}
        for i, ten in enumerate(VUNG_BAM):
            nut = CongTac(ten, self)
            nut.move(36 + i * 116, 490)
            nut.toggled.connect(lambda bat, ten=ten: self.khi_bat_tat(ten, bat))
            self.cong_tac[ten] = nut
        for i, (chu, bat) in enumerate((("Bật tất cả", True), ("Tắt tất cả", False))):
            nut = QPushButton(chu, self)
            nut.setGeometry(36 + i * 116, 644, 104, 34)
            nut.setCursor(Qt.PointingHandCursor)
            nut.clicked.connect(lambda _, bat=bat: self.dat_tat_ca(bat))
            nut.setStyleSheet(
                "QPushButton { color: white; background: #1f4d45; border: none; font-size: 14px; }"
                "QPushButton:hover { background: #2a6359; }"
                f"QPushButton:focus {{ border: 2px solid {CAM}; }}")

        # 3 đồng hồ đo
        self.dong_ho_do = [
            DongHoDo("Nhiệt độ", "°C", 1, (24, 38), 33, "Nóng quá, bật quạt đi", True, self),
            DongHoDo("Độ ẩm", "%", 1, (40, 80), 55, "Khô quá, bật phun sương", False, self),
            DongHoDo("Khí gas", "ppm", 0, (150, 350), 300, "Gas cao, bật còi báo", True, self),
        ]
        for i, o in enumerate(self.dong_ho_do):
            o.move(516 + i * 186, 488)

        self.setFocusPolicy(Qt.ClickFocus)
        self.setFocus()  # lúc mới mở chưa chọn công tắc nào
        self.cam_bien = CamBienMoPhong()
        self.doc_cam_bien()
        self.dong_ho = QTimer(self)
        self.dong_ho.timeout.connect(self.doc_cam_bien)
        self.dong_ho.start(1000)

    def khi_bat_tat(self, ten, bat):
        # Có phần cứng thật (ESP32...) thì gửi lệnh Serial / MQTT tại đây
        print(f"{ten}: {'ON' if bat else 'OFF'}")
        self.phong.dat_thiet_bi(ten, bat)

    def dat_tat_ca(self, bat):
        for nut in self.cong_tac.values():
            nut.setChecked(bat)

    def doc_cam_bien(self):
        so_lieu = self.cam_bien.doc(self.cong_tac[QUAT].isChecked(),
                                    self.cong_tac[PHUN_SUONG].isChecked())
        for o, gia_tri in zip(self.dong_ho_do, so_lieu):
            o.cap_nhat(gia_tri)

    def paintEvent(self, _):
        ve = QPainter(self)
        ve.fillRect(self.rect(), QColor(NEN_DUOI))
        for i, ten in enumerate(VUNG_BAM):
            viet(ve, (26 + i * 116, 608, 112, 22), ten, 13, "#ffffff", False, Qt.AlignCenter)
        viet(ve, (300, 650, 190, 22), "Cảm biến: số liệu mô phỏng", 13, CHU_MO)


if __name__ == "__main__":
    # Để print() tiếng Việt không lỗi khi chạy bằng nút Run của VS Code
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
    app = QApplication(sys.argv)
    cua_so = CuaSoChinh()
    cua_so.show()
    sys.exit(app.exec_())
