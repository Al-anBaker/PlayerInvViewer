from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QLabel, QPushButton, QGridLayout, QVBoxLayout, QHBoxLayout, QToolTip
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont
from PySide6.QtCore import Qt
import sys
import requests
from nbtlib import load
import json

MAIN_SLOTS = 27
HOTBAR_SLOTS = 9
ARMOR_SLOTS = 4
OFFHAND_SLOTS = 1
ENDER_SLOTS = 27
ICON_SIZE = 40

ITEM_ASSET_BASE = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.4/assets/minecraft/textures/item/'
BLOCK_ASSET_BASE = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.4/assets/minecraft/textures/block/'
ENTITY_ASSET_BASE = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.4/assets/minecraft/textures/entity/'

ROMAN_NUMERALS = {1:'I',2:'II',3:'III',4:'IV',5:'V',6:'VI',7:'VII',8:'VIII',9:'IX',10:'X'}
POTION_TIMES = {1: '1:30', 2: '3:00', 3: '4:30', 4: '6:00'}

def to_roman(num):
    return ROMAN_NUMERALS.get(num, str(num))

class InventoryGrid(QWidget):
    def __init__(self, slots, cols):
        super().__init__()
        self.layout = QGridLayout(self)
        self.layout.setSpacing(4)
        self.slots = []
        for i in range(slots):
            label = QLabel()
            label.setFixedSize(ICON_SIZE, ICON_SIZE)
            label.setStyleSheet('background:#333')
            label.setAlignment(Qt.AlignBottom | Qt.AlignRight)
            label.setMouseTracking(True)
            label.enterEvent = self.make_hover_handler(label)
            self.layout.addWidget(label, i // cols, i % cols)
            self.slots.append(label)

    def make_hover_handler(self, label):
        def handler(event):
            if label.toolTip():
                QToolTip.showText(event.globalPos(), label.toolTip(), label)
        return handler

    def clear(self):
        for lbl in self.slots:
            lbl.clear()
            lbl.setToolTip('')

class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Minecraft Player.dat Inventory Viewer')
        self.icons = {}
        self.names_cache = {}

        open_btn = QPushButton('Open player.dat')
        open_btn.clicked.connect(self.open_file)

        self.player_label = QLabel('')
        self.player_label.setAlignment(Qt.AlignCenter)

        self.armor = InventoryGrid(ARMOR_SLOTS, 1)
        self.offhand = InventoryGrid(OFFHAND_SLOTS, 1)
        self.main = InventoryGrid(MAIN_SLOTS, 9)
        self.hotbar = InventoryGrid(HOTBAR_SLOTS, 9)
        self.ender = InventoryGrid(ENDER_SLOTS, 9)

        armor_box = QHBoxLayout()
        armor_box.addWidget(self.armor)
        armor_box.addWidget(self.offhand)

        top = QVBoxLayout()
        top.addWidget(open_btn)
        top.addWidget(self.player_label)

        inv_box = QVBoxLayout()
        inv_box.addLayout(armor_box)
        inv_box.addWidget(self.main)
        inv_box.addWidget(self.hotbar)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addLayout(inv_box)
        layout.addWidget(QLabel('Ender Chest'))
        layout.addWidget(self.ender)

    def load_icon(self, item_id):
        if item_id in self.icons:
            return self.icons[item_id]

        urls = [
            ITEM_ASSET_BASE + item_id.replace('minecraft:', '') + '.png',
            BLOCK_ASSET_BASE + item_id.replace('minecraft:', '') + '.png',
            ENTITY_ASSET_BASE + item_id.replace('minecraft:', '/') + item_id.replace('minecraft:', '') +.png'
        ]

        for url in urls:
            try:
                r = requests.get(url, timeout=5)
                r.raise_for_status()
                pix = QPixmap()
                pix.loadFromData(r.content)
                pix = pix.scaled(ICON_SIZE, ICON_SIZE, Qt.KeepAspectRatio, Qt.FastTransformation)
                self.icons[item_id] = pix
                return pix
            except Exception:
                continue

        pix = QPixmap(ICON_SIZE, ICON_SIZE)
        pix.fill(Qt.darkGray)
        self.icons[item_id] = pix
        return pix

    def get_item_name(self, item):
        if item['id'] in ['minecraft:written_book', 'minecraft:writable_book']:
            tag = item.get('tag', {})
            if 'title' in tag:
                return tag['title']
        display = item.get('tag', {}).get('display', {})
        if 'Name' in display:
            try:
                name_obj = json.loads(display['Name'])
                if 'text' in name_obj:
                    return name_obj['text']
            except Exception:
                return display['Name']
        item_id = item['id']
        if item_id in self.names_cache:
            return self.names_cache[item_id]
        name = item_id.replace('minecraft:', '').replace('_', ' ').title()
        self.names_cache[item_id] = name
        return name

    def get_enchantments(self, item):
        ench_list = []
        if item['id'] == 'minecraft:enchanted_book':
            ench_list = item.get('tag', {}).get('StoredEnchantments', [])
        else:
            ench_list = item.get('tag', {}).get('Enchantments', [])
            if not ench_list:
                ench_list = item.get('tag', {}).get('ench', [])
        ench_texts = []
        for ench in ench_list:
            eid = ench.get('id', '')
            lvl = ench.get('lvl', 1)
            ench_name = eid.replace('minecraft:', '').replace('_', ' ').title()
            ench_texts.append(f'{ench_name} {to_roman(lvl)}')
        return ench_texts

    def get_potion_effects(self, item):
        effects = []
        if 'Potion' in item.get('tag', {}):
            potion_tag = item['tag']['Potion']
            duration = POTION_TIMES.get(1, '')
            effects.append(f'{potion_tag.replace("minecraft:", "").replace("_", " ").title()} I ({duration})')
        if 'CustomPotionEffects' in item.get('tag', {}):
            for effect in item['tag']['CustomPotionEffects']:
                effect_id = effect.get('Id', 0)
                amplifier = effect.get('Amplifier', 0)
                duration_val = effect.get('Duration', 0)
                effects.append(f'{effect_id} {to_roman(amplifier + 1)} ({duration_val}s)')
        return effects

    def place_item(self, grid, index, item):
        if index < 0 or index >= len(grid.slots):
            return
        try:
            item_id = item['id']
            count = int(item['Count'])
            pix = self.load_icon(item_id)
            if count > 1:
                pix_overlay = QPixmap(pix)
                painter = QPainter(pix_overlay)
                painter.setPen(QColor('white'))
                painter.setFont(QFont('Arial', 10, QFont.Bold))
                painter.drawText(pix_overlay.rect(), Qt.AlignBottom | Qt.AlignRight, str(count))
                painter.end()
                pix = pix_overlay
            lbl = grid.slots[index]
            lbl.setPixmap(pix)
            item_name = self.get_item_name(item)
            ench_texts = self.get_enchantments(item)
            potion_texts = self.get_potion_effects(item) if 'potion' in item_id else []
            tooltip = f'{item_name} ({item_id})\nCount: {count}'
            if ench_texts:
                tooltip += '\n' + '\n'.join(ench_texts)
            if potion_texts:
                tooltip += '\n' + '\n'.join(potion_texts)
            lbl.setToolTip(tooltip)
        except Exception:
            pass

    def uuid_from_nbt(self, root):
        if 'UUID' in root:
            parts = root['UUID']
            hexs = ''.join(f'{(p & 0xffffffff):08x}' for p in parts)
            return f'{hexs[:8]}-{hexs[8:12]}-{hexs[12:16]}-{hexs[16:20]}-{hexs[20:]}'
        if 'UUIDMost' in root and 'UUIDLeast' in root:
            val = (root['UUIDMost'] << 64) | (root['UUIDLeast'] & ((1 << 64) - 1))
            hexs = f'{val:032x}'
            return f'{hexs[:8]}-{hexs[8:12]}-{hexs[12:16]}-{hexs[16:20]}-{hexs[20:]}'
        return None

    def resolve_username(self, uuid):
        try:
            r = requests.get(f'https://sessionserver.mojang.com/session/minecraft/profile/{uuid}', timeout=5)
            if r.status_code == 200:
                return r.json().get('name', uuid)
        except Exception:
            pass
        return uuid

    def clear_all(self):
        for g in [self.armor, self.offhand, self.main, self.hotbar, self.ender]:
            g.clear()

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open player.dat', '', 'Minecraft DAT (*.dat)')
        if not path:
            return
        try:
            nbt = load(path)
        except Exception:
            return

        self.clear_all()

        uuid = self.uuid_from_nbt(nbt)
        if uuid:
            self.player_label.setText(self.resolve_username(uuid))

        for item in nbt.get('Inventory', []):
            slot = item['Slot']
            if 0 <= slot <= 8:
                self.place_item(self.hotbar, slot, item)
            elif 9 <= slot <= 35:
                self.place_item(self.main, slot - 9, item)
            elif 100 <= slot <= 103:
                self.place_item(self.armor, 103 - slot, item)
            elif slot == 40:
                self.place_item(self.offhand, 0, item)

        for item in nbt.get('EnderItems', []):
            self.place_item(self.ender, item['Slot'], item)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = App()
    w.show()
    sys.exit(app.exec())
