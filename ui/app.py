import asyncio
import logging
import flet as ft

from core.main import app as graph_app, memory_store
from ui.sessions import (
    new_session_id, list_sessions, save_session, load_session, delete_session,
)

logger = logging.getLogger(__name__)

BADGE_STYLES = {
    "local":           ("LOCAL",     ft.Colors.GREEN_700),
    "escalated_tier1": ("TIER 1",    ft.Colors.BLUE_700),
    "escalated_tier2": ("REASONING", ft.Colors.PURPLE_700),
    "escalated_stub":  ("STUB",      ft.Colors.GREY_700),
}


def _badge(resolution):
    label, color = BADGE_STYLES.get(resolution or "local", ("?", ft.Colors.GREY_500))
    return ft.Container(
        content=ft.Text(label, size=10, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
        bgcolor=color,
        padding=ft.Padding.symmetric(horizontal=6, vertical=2),
        border_radius=4,
    )


def _user_bubble(text):
    return ft.Row(
        [ft.Container(
            content=ft.Text(text, selectable=True, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.BLUE_700,
            padding=12,
            border_radius=10,
        )],
        alignment=ft.MainAxisAlignment.END,
    )


def _assistant_bubble(text, resolution=None):
    return ft.Column([
        ft.Row([_badge(resolution)], alignment=ft.MainAxisAlignment.START),
        ft.Container(
            content=ft.Markdown(
                text,
                selectable=True,
                extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
                code_theme="monokai",
            ),
            bgcolor=ft.Colors.GREY_200,
            padding=12,
            border_radius=10,
        ),
    ], spacing=4)


class JarvisApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.session_id = new_session_id()
        self.state = self._fresh_state()
        self.chat_view = ft.ListView(expand=True, spacing=12, padding=15, auto_scroll=True)
        self.sessions_column = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=4)
        self.input = ft.TextField(
            hint_text="Сообщение...",
            expand=True,
            border_radius=20,
            on_submit=self._on_send,
        )
        self.send_btn = ft.IconButton(ft.Icons.SEND, on_click=self._on_send, icon_color=ft.Colors.BLUE_700)
        self.status = ft.Text("Готов", size=11, color=ft.Colors.GREY_600)

    def _fresh_state(self):
        return {
            "messages": [], "intent": "",
            "conscious_state": {"user_intent": "", "current_task": "", "constraints": []},
            "bounded_evidence": [], "state_hash": "", "resolution": None,
            "mean_token_prob": 0.0, "memory_processed": False,
        }

    def _refresh_sessions(self):
        self.sessions_column.controls.clear()
        for s in list_sessions():
            active = s["id"] == self.session_id
            self.sessions_column.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Text(
                            s["title"][:28], size=12, expand=True,
                            color=ft.Colors.BLUE_700 if active else ft.Colors.BLACK_87,
                            weight=ft.FontWeight.BOLD if active else ft.FontWeight.NORMAL,
                        ),
                        ft.IconButton(
                            ft.Icons.CLOSE, icon_size=12,
                            on_click=lambda e, sid=s["id"]: self._delete_session(sid),
                        ),
                    ], spacing=0),
                    padding=ft.Padding.symmetric(horizontal=8, vertical=6),
                    bgcolor=ft.Colors.BLUE_50 if active else None,
                    border_radius=4,
                    on_click=lambda e, sid=s["id"]: self._switch_session(sid),
                )
            )
        self.page.update()

    def _new_session(self, e=None):
        if self.state["messages"]:
            save_session(self.session_id, self.state["messages"])
        self.session_id = new_session_id()
        self.state = self._fresh_state()
        self.chat_view.controls.clear()
        self._refresh_sessions()

    def _switch_session(self, sid):
        if sid == self.session_id:
            return
        if self.state["messages"]:
            save_session(self.session_id, self.state["messages"])
        data = load_session(sid)
        if not data:
            return
        self.session_id = sid
        self.state = self._fresh_state()
        self.state["messages"] = data["messages"]
        self.chat_view.controls.clear()
        for m in data["messages"]:
            if m["role"] == "user":
                self.chat_view.controls.append(_user_bubble(m["content"]))
            else:
                self.chat_view.controls.append(
                    _assistant_bubble(m["content"], m.get("resolution"))
                )
        self._refresh_sessions()

    def _delete_session(self, sid):
        delete_session(sid)
        if sid == self.session_id:
            self.session_id = new_session_id()
            self.state = self._fresh_state()
            self.chat_view.controls.clear()
        self._refresh_sessions()

    def _clear_memory(self, e):
        cur = memory_store._conn.cursor()
        cur.execute("DELETE FROM facts")
        cur.execute("DELETE FROM merge_log")
        memory_store._conn.commit()
        self.page.open(ft.SnackBar(ft.Text("Память очищена")))

    def _show_facts(self, e):
        facts = memory_store.all_facts(limit=100)
        if not facts:
            self.page.open(ft.SnackBar(ft.Text("Память пуста")))
            return
        content = ft.Column(
            [ft.Text(f"[{f['topic'] or '—'}] {f['text']}", selectable=True) for f in facts],
            scroll=ft.ScrollMode.AUTO,
        )
        dlg = ft.AlertDialog(
            title=ft.Text(f"Факты о пользователе ({len(facts)})"),
            content=ft.Container(content, width=600, height=400),
            actions=[ft.TextButton("Закрыть", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    async def _on_send(self, e):
        text = self.input.value.strip()
        if not text:
            return
        self.input.value = ""
        self.send_btn.disabled = True
        self.status.value = "Джарвис думает..."
        self.chat_view.controls.append(_user_bubble(text))
        self.page.update()

        self.state["messages"].append({"role": "user", "content": text})

        try:
            self.state = await asyncio.to_thread(
                graph_app.invoke, self.state, {"recursion_limit": 10}
            )
        except Exception as ex:
            logger.exception("graph failed")
            self.chat_view.controls.append(_assistant_bubble(f"[Ошибка]: {ex}"))
            self.send_btn.disabled = False
            self.status.value = "Ошибка"
            self.page.update()
            return

        if self.state["messages"] and self.state["messages"][-1]["role"] == "assistant":
            last = self.state["messages"][-1]
            self.chat_view.controls.append(
                _assistant_bubble(last["content"], self.state.get("resolution"))
            )
        else:
            self.chat_view.controls.append(_assistant_bubble("(нет ответа)"))

        save_session(self.session_id, self.state["messages"])
        self.send_btn.disabled = False
        self.status.value = f"Intent: {self.state.get('intent', '—')}"
        self._refresh_sessions()

    def build(self):
        self.page.title = "Джарвис"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0
        self.page.window.width = 1100
        self.page.window.height = 750

        header = ft.Container(
            content=ft.Row([
                ft.Text("🤖  Джарвис", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Row([
                    ft.IconButton(ft.Icons.ADD, icon_color=ft.Colors.WHITE,
                                  tooltip="Новая сессия", on_click=self._new_session),
                    ft.IconButton(ft.Icons.CLEANING_SERVICES, icon_color=ft.Colors.WHITE,
                                  tooltip="Очистить память", on_click=self._clear_memory),
                    ft.IconButton(ft.Icons.LIST, icon_color=ft.Colors.WHITE,
                                  tooltip="Показать факты", on_click=self._show_facts),
                ], spacing=0),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            bgcolor=ft.Colors.BLUE_GREY_900,
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        )

        sidebar = ft.Container(
            content=ft.Column([
                ft.Container(
                    content=ft.Text("Сессии", size=13, weight=ft.FontWeight.BOLD),
                    padding=ft.Padding.only(left=8, top=8, bottom=4),
                ),
                self.sessions_column,
            ]),
            width=220,
            bgcolor=ft.Colors.GREY_100,
            padding=8,
        )

        chat_area = ft.Container(
            content=ft.Column([
                self.chat_view,
                ft.Container(
                    content=ft.Row([self.input, self.send_btn], spacing=8),
                    padding=10,
                ),
                ft.Container(content=self.status, padding=ft.Padding.only(left=15, bottom=6)),
            ], expand=True, spacing=0),
            expand=True,
        )

        layout = ft.Row(
            [sidebar, ft.VerticalDivider(width=1), chat_area],
            expand=True, spacing=0,
        )

        self.page.add(ft.Column([header, layout], expand=True, spacing=0))
        self._refresh_sessions()


def main(page: ft.Page):
    JarvisApp(page).build()


if __name__ == "__main__":
    ft.run(main)
