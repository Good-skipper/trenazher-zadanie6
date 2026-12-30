# -*- coding: utf-8 -*-
"""Тренажёр «ОГЭ, задание 6: орфографический анализ» (9 класс).

Этапы: теория → регистрация (ФИ + класс) → режим (тренировка/зачёт) → практика
(указать варианты, в которых дано верное объяснение написания выделенного
слова; вписать номера ответов цифрами) → результат. Ответ проверяется как
набор цифр 1–5: порядок, пробелы и запятые не важны (134 = 431 = 1, 3, 4),
засчитывается только полное совпадение набора. Результаты пишутся в Google
Sheets (вкладка «результаты_задание6» общей таблицы тренажёров); при сбое —
очередь повтора + локальный CSV. Пароль учителя — раздел статистики.

Специфика тренажёра (в этом файле и bank.py): банк, нормализация ответа
«множество цифр 1–5», экран вопроса/разбора с пятью вариантами «слово —
объяснение», разрез журнала по 5 темам орфографии (по вариантам задания).
Общий код всех тренажёров — в core.py (ядро; версия видна в разделе учителя).
"""

from __future__ import annotations

import re

import streamlit as st

import bank
import core

CFG = {
    # интерфейс
    "page_title": "Тренажёр: ОГЭ задание 6 (9 класс)",
    "page_icon": "📝",
    "header": "📝 Тренажёр: ОГЭ, задание 6",
    "subheader": "**Орфографический анализ · 9 класс**",
    "intro_md": ("Дальше: регистрация → тренировка или зачёт. В каждом задании нужно "
                 "указать варианты, в которых дано верное объяснение написания "
                 "выделенного слова (2–3 верных ответа), и вписать номера ответов "
                 "цифрами (например: 134). Порядок цифр не важен."),
    "sidebar_md": "### Тренажёр\n**ОГЭ, задание 6** · орфографический анализ · 9 класс",
    "grade_example": "9а",
    # попытка
    "quiz_size": bank.QUIZ_SIZE,
    "quiz_time_min": bank.QUIZ_TIME_MIN,
    "answer_placeholder": "например, 134",
    "answer_max_chars": 8,
    "empty_answer_msg": "Впиши номера ответов цифрами.",
    # журнал
    "worksheet_default": bank.WORKSHEET_DEFAULT,
    "use_worksheet_secret": True,
    "csv_filename": bank.CSV_NAME,
    "columns": bank.JOURNAL_COLUMNS,
    "numeric_columns": bank.JOURNAL_NUMERIC,
    "legacy_header": None,
    # контент и колбэки
    "theory_md": bank.THEORY_MARKDOWN,
    "build_quiz": lambda mode: bank.build_quiz(bank.QUIZ_SIZE),
}

st.set_page_config(page_title=CFG["page_title"], page_icon=CFG["page_icon"],
                   layout="centered")
core.init_state()
core.validate_bank_guard()


# ------------------------------------------------------------------ колбэки журнала
def _unanswered_entry(q: dict) -> dict:
    return {"options": q["options"], "given": "—",
            "right": " / ".join(q["keys"]), "ok": False}


def _mistakes_line(a: dict) -> str:
    return (f"«{a['options'][0]['w'][:45]}…»: дано «{a['given']}», "
            f"верно «{a['right']}»")


def _option_verdicts(a: dict) -> dict:
    """Для каждого варианта задания (1–5): оценён ли он верно.

    Вариант оценён верно, если ученик включил его в ответ тогда и только
    тогда, когда он входит в ключ. Неотвеченное задание и ответ с цифрами
    вне 1–5 (или без цифр) считаются неверными по всем вариантам.
    """
    raw = a["given"] or ""
    if raw == "—" or re.search(r"[06-9]", raw) or not re.search(r"[1-5]", raw):
        return {i: False for i in range(1, len(a["options"]) + 1)}
    right = {int(d) for d in re.findall(r"[1-5]", a["right"])}
    given = {int(d) for d in re.findall(r"[1-5]", raw)}
    return {i: ((i in given) == (i in right))
            for i in range(1, len(a["options"]) + 1)}


def _theme_stats(answers: list[dict]) -> dict:
    stats = {th: [0, 0] for th in bank.THEME_ORDER}
    for a in answers:
        verdicts = _option_verdicts(a)
        for i, o in enumerate(a["options"], 1):
            th = o["theme"]
            stats[th][1] += 1
            if verdicts[i]:
                stats[th][0] += 1
    return stats


def _stat_columns(answers: list[dict]) -> dict:
    # разрез по темам орфографии (по вариантам задания)
    stats = _theme_stats(answers)
    return {f"тема_{th}": (f"{s}/{m}" if m else "")
            for th, (s, m) in stats.items()}


def _weak_caption(answers: list[dict]) -> str | None:
    stats = _theme_stats(answers)
    weak = [(th, s, m) for th in bank.THEME_ORDER for s, m in [stats[th]]
            if m and s < m]
    if not weak:
        return None
    return "Слабые места: " + "; ".join(
        f"{bank.THEME_NAMES[th]} ({s}/{m})" for th, s, m in weak)


def _mistakes_lines(wrong: list[dict]) -> list[str]:
    lines = []
    for a in wrong:
        given_part = "" if a["given"] == "—" else f", дано «{core.md_escape(a['given'])}»"
        right = set("".join(re.findall(r"[1-5]", a["right"])))
        opts = []
        for i, o in enumerate(a["options"], 1):
            mark = "✅ " if str(i) in right else ""
            opts.append(f"{mark}{i}) **{o['w']}** — {o['e']}")
        themes = []
        for o in a["options"]:
            if o["theme"] not in themes:
                themes.append(o["theme"])
        theme_names = ", ".join(bank.THEME_NAMES[t] for t in themes)
        lines.append(
            f"- **Темы: {theme_names}** → верный ответ **{a['right']}**{given_part}\n\n  "
            + "\n\n  ".join(opts)
            + "\n\n  " + bank.explain({"options": a["options"]}))
    return lines


def finish() -> None:
    core.finish_attempt(CFG, unanswered_entry=_unanswered_entry,
                        mistakes_line=_mistakes_line, stat_columns=_stat_columns)


# ------------------------------------------------------------------ экран вопроса
def _render_ask(q: dict) -> None:
    st.markdown(bank.task_text_md(q), unsafe_allow_html=True)
    st.caption("Впиши номера верных ответов цифрами (2–3 цифры), например: 134")
    given = st.text_input("Ответ", placeholder=CFG["answer_placeholder"],
                          max_chars=CFG["answer_max_chars"], autocomplete="off")
    if st.button("Ответить", type="primary", use_container_width=True):
        if not given.strip():
            st.error(CFG["empty_answer_msg"])
        else:
            _record(q, given)


def _record(q: dict, given: str) -> None:
    ok = bank.check_answer(given, q["keys"])
    st.session_state.flush_msg = None  # статус досылки прошлой попытки уже неактуален
    right_list = " / ".join(q["keys"])
    right_digits = set("".join(re.findall(r"[1-5]", right_list)))
    st.session_state.answers.append({
        "options": q["options"],
        "given": given.strip(),
        "right": right_list,
        "ok": ok,
    })
    st.session_state.feedback = {
        "ok": ok,
        "given_md": f"«{core.md_escape(given.strip())}»",
        "right_md": f"«{right_list}»",
        "extra_md": [f"{'✅ ' if str(i) in right_digits else ''}{i}) **{o['w']}** — {o['e']}"
                     for i, o in enumerate(q["options"], 1)],
        "expl_md": bank.explain(q),
    }
    st.rerun()


def _show_feedback(fb: dict) -> None:
    core.render_feedback(fb, finish)


def render_question() -> None:
    core.quiz_screen(CFG, _render_ask, _show_feedback, finish)


# ------------------------------------------------------------------ роутер
screens = {
    "theory": lambda: core.render_theory(CFG),
    "register": lambda: core.render_register(CFG),
    "quiz": render_question,
    "result": lambda: core.render_result(CFG, _weak_caption, _mistakes_lines),
    "admin": lambda: core.render_admin(CFG),
}
core.router(CFG, screens)
