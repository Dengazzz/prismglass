"""PrismGlass: interface language (English by default, Russian translation).

The language is taken from ~/.config/prismglassrc [General] Language:
  auto — from the system language (LANGUAGE / LC_ALL / LC_MESSAGES / LANG),
  en   — English,
  ru   — Russian.
"""
import configparser
import os
from pathlib import Path

RC = Path.home() / ".config/prismglassrc"


def language():
    cp = configparser.ConfigParser()
    cp.optionxform = str
    try:
        cp.read(RC)
    except configparser.Error:
        pass
    lang = cp.get("General", "Language", fallback="auto").strip().lower()
    if lang in ("en", "ru"):
        return lang
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var, "")
        if v:
            return "ru" if v.split(":")[0].lower().startswith("ru") else "en"
    return "en"


LANG = language()

RU = {
    # presets, accents
    "Transparent": "Прозрачное",
    "Balanced": "Сбалансированное",
    "Frosted": "Матовое",
    "Solid": "Плотное",
    "Blue": "Синий",
    "Purple": "Фиолетовый",
    "Pink": "Розовый",
    "Red": "Красный",
    "Orange": "Оранжевый",
    "Yellow": "Жёлтый",
    "Green": "Зелёный",
    "Graphite": "Графит",
    # window, tabs, buttons
    "PrismGlass Settings": "Настройки PrismGlass",
    "Glass": "Стекло",
    "Windows": "Окна",
    "Depth": "Глубина",
    "Color and Mode": "Цвет и режим",
    "Panel": "Панель",
    "Defaults": "По умолчанию",
    "Apply": "Применить",
    "Close": "Закрыть",
    "Done.": "Готово.",
    "Done: the theme was rebuilt.": "Готово: тема пересобрана.",
    "There are changes — press “Apply”.": "Есть изменения — нажми «Применить».",
    "Applying…": "Применяю…",
    "Rebuilding the theme, the panel will restart…": "Пересобираю тему, панель перезапустится…",
    "Error: ": "Ошибка: ",
    "code {}": "код {}",
    # Glass tab
    "How much windows, the panel and menus let through what is beneath them, and how strongly it is blurred.":
        "Насколько окна, панель и меню пропускают то, что под ними, и насколько сильно это размыто.",
    "Presets": "Готовые наборы",
    "solid": "плотно",
    "transparent": "прозрачно",
    "Window transparency:": "Прозрачность окон:",
    "Panel transparency:": "Прозрачность панели:",
    "Menu transparency:": "Прозрачность меню:",
    "Frost (for everything):": "Матовость (для всего):",
    "weak": "слабо",
    "strong": "сильно",
    "Grain:": "Зерно:",
    "smooth": "гладко",
    "grainy": "зернисто",
    "Edge refraction:": "Преломление по краям:",
    "none": "нет",
    "Glass for Telegram, Discord and VS Code": "Стекло для Telegram, Discord и VS Code",
    "Fine tuning": "Тонкая настройка",
    "Window, panel and menu transparency are set separately and applied with “Apply”; Qt apps "
    "(Dolphin, Kate…) pick it up after they restart — the settings offer to reopen them. Frost, grain and refraction are shared by all "
    "glass: the KWin blur effect cannot use a different strength per window, so a window is made "
    "“more frosted” by lowering its transparency.":
        "Прозрачность окон, панели и меню задаётся отдельно и применяется кнопкой «Применить»; окна "
        "программ на Qt (Dolphin, Kate…) получат её после своего перезапуска — настройки предложат перезапустить их. Матовость, зерно и "
        "преломление — одни на всё стекло: эффект размытия KWin не умеет разную силу для разных окон, "
        "поэтому окно делается «матовее» уменьшением его прозрачности.",
    # Windows tab
    "PrismGlass — matches the theme": "PrismGlass — в стиле темы",
    "Breeze — standard, uses the theme colors": "Breeze — стандартное, берёт цвета темы",
    "Your own, chosen in System Settings": "Своё, выбранное в Параметрах системы",
    "Window decoration:": "Оформление окон:",
    "Colored circles, symbol on hover (macOS)": "Цветные кружки, символ при наведении (macOS)",
    "Colored circles with symbols": "Цветные кружки с символами",
    "Glass circles, close turns red": "Стеклянные кружки, закрыть краснеет",
    "Circles in the accent color": "Кружки в цвет акцента",
    "Glass tiles (Windows-like)": "Стеклянные плитки (как в Windows)",
    "Button style:": "Стиль кнопок:",
    "Small": "Мелкие",
    "Medium": "Обычные",
    "Large": "Крупные",
    "Extra large": "Очень крупные",
    "Button size:": "Размер кнопок:",
    "Left, like macOS": "Слева, как в macOS",
    "Right, like Windows": "Справа, как в Windows",
    "Window buttons:": "Кнопки окна:",
    "Minimize": "Свернуть",
    "Maximize": "Развернуть",
    "Close,": "Закрыть,",
    "Which buttons:": "Какие кнопки:",
    "Left": "Слева",
    "Center": "По центру",
    "Right": "Справа",
    "Window title:": "Заголовок окна:",
    "sharp": "острые",
    "round": "круглые",
    "Corner rounding:": "Скругление углов:",
    "deep": "глубокая",
    "Window shadow:": "Тень окон:",
    "None": "Нет",
    "Subtle highlight": "Едва заметный блик",
    "Bright highlight": "Яркий блик",
    "Window edge:": "Кромка окна:",
    "Everything on this tab applies by itself within a second, the panel is not restarted. The "
    "decoration can also be changed in System Settings: the theme notices it and does not override "
    "it. Breeze follows the theme colors and accent; third-party image decorations (Aurorae) do not, "
    "they have their own colors.":
        "Всё на этой вкладке применяется само через секунду, панель не перезапускается. Оформление "
        "можно сменить и в «Параметрах системы»: тема заметит это и не будет его перебивать. Breeze "
        "подстраивается под цвета и акцент темы; чужие оформления-картинки (Aurorae) — нет, у них "
        "свои цвета.",
    # Depth tab
    "As if a flashlight shines on the windows from the screen. The active window is closer to the "
    "light — its shadow is wider, softer and lighter. Inactive windows rest against the wallpaper — "
    "their shadow is short, dark and crisp; they can also be dimmed. Menus and popups float above "
    "everything.":
        "Как будто на окна светят фонариком со стороны экрана. Активное окно ближе к свету — его тень "
        "шире, мягче и светлее. Неактивные окна прижаты к обоям — тень короткая, тёмная и чёткая; их "
        "можно ещё и притушить. Меню и всплывающие окна парят выше всех.",
    "flat": "плоско",
    ("depth", "deep"): "объёмно",
    "Overall depth:": "Общая глубина:",
    "at the wall": "у стены",
    "at the flashlight": "у фонарика",
    "Active window: closeness to light:": "Активное окно: близость к свету:",
    "short": "короткая",
    "like the active one": "как у активного",
    "Inactive shadow: size:": "Тень неактивного: размер:",
    "light": "светлая",
    "dark, crisp": "тёмная, чёткая",
    "Inactive shadow: density:": "Тень неактивного: плотность:",
    "same as active": "как активное",
    "noticeably": "заметно",
    "Window right below the active one is smaller by:": "Окно сразу под активным меньше на:",
    "all at one depth": "все на одной глубине",
    "steep staircase": "крутая лестница",
    "Each further layer is smaller by another:": "Каждый следующий слой ещё меньше на:",
    "Number of depth layers:": "Сколько слоёв глубины:",
    "instant": "мгновенно",
    "slow": "медленно",
    "{} ms": "{} мс",
    "Depth change speed:": "Скорость смены глубины:",
    "Animation style:": "Стиль анимации:",
    "Even and quick": "Ровно и быстро",
    "Smooth: speeds up and slows down": "Плавно: разгон и торможение",
    "Quick start, soft stop": "Быстрый старт, мягкая остановка",
    "Springy: a slight overshoot": "Пружинисто: с лёгким перелётом",
    "Dim inactive windows:": "Притушить неактивные окна:",
    "Active and inactive windows": "Активное и неактивные окна",
    "low": "низко",
    "high": "высоко",
    "Menus and popups:": "Меню и всплывающие окна:",
    "Menus, tooltips and popups": "Меню, подсказки и всплывающие окна",
    "“Overall depth” moves the three sliders below it at once; they can be adjusted separately. "
    "Windows change within a second; menus with “Apply” (Qt apps see the new menu shadows after "
    "they restart).":
        "«Общая глубина» двигает сразу три ползунка под ней, их можно подправить по отдельности. Окна "
        "меняются через секунду; меню — кнопкой «Применить» (программы на Qt увидят новые тени меню "
        "после перезапуска).",
    # Color tab
    "Light": "Светлая",
    "Dark": "Тёмная",
    "Automatic": "Автоматически",
    "Theme:": "Тема:",
    "Accent color:": "Акцентный цвет:",
    "Folders in the accent color": "Папки в цвет акцента",
    "Color": "Цвет",
    "“Automatic” is light by day and dark at night, following the Plasma night color schedule. "
    "The accent colors selection, switches, sliders, links and window buttons on hover. Applied with "
    "“Apply”; open Qt apps get the new color after they restart.":
        "«Автоматически» — светлая днём и тёмная ночью, по расписанию ночной цветовой схемы Plasma. "
        "Акцент красит выделение, переключатели, ползунки, ссылки и кнопки окна при наведении. "
        "Применяется кнопкой «Применить»; открытые программы на Qt получат новый цвет после перезапуска.",
    "Language:": "Язык:",
    "As in the system": "Как в системе",
    "Language": "Язык",
    "The interface language changes the next time the settings are opened.":
        "Язык интерфейса сменится при следующем открытии настроек.",
    # reopening Qt apps
    "Restart them": "Перезапустить их",
    "Not now": "Не сейчас",
    "These open apps show the new look after they are reopened: {}.":
        "Эти открытые программы покажут новый вид после перезапуска: {}.",
    "Closing the apps…": "Закрываю программы…",
    "Reopened: {}.": "Перезапущены: {}.",
    "Still open (not closed): {}.": "Остались открытыми (не закрылись): {}.",
    # Panel tab
    "Bottom": "Снизу",
    "Top": "Сверху",
    "Screen edge:": "Край экрана:",
    "thin": "тонкая",
    "thick": "толстая",
    "Thickness:": "Толщина:",
    "Fit content, like a Dock": "По содержимому, как Dock",
    "Full length": "На всю длину",
    "Length:": "Длина:",
    "Dodge windows": "Уклоняться от окон",
    "Always visible": "Всегда видна",
    "Auto-hide": "Скрывать автоматически",
    "Windows can cover it": "Окна могут перекрывать",
    "Visibility:": "Видимость:",
    "Glass, denser with a maximized window": "Стекло, плотнее при развёрнутом окне",
    "Opaque": "Плотная",
    "Background:": "Фон:",
    "Floating, with a gap from the edge": "Парящая, с отступом от края",
    "Tray icons sized to the panel": "Значки трея по размеру панели",
    "Date": "Дата",
    "Seconds": "Секунды",
    "Clock:": "Часы:",
    "Everything on this tab changes right away, without restarting the panel.":
        "Всё на этой вкладке меняется сразу, без перезапуска панели.",
}


def _(text, ctx=None):
    """Translate an English interface string (ctx tells apart equal English words)."""
    if LANG == "ru":
        return RU.get((ctx, text)) or RU.get(text, text)
    return text
