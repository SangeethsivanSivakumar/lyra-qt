"""Reusable login and registration layouts. Signals hand requests to the host app."""

from functools import partial

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import (
    QBoxLayout,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .common import ReturnAction, label_text, panel, role, valid_email
from .inputs import _tokens, button, input_
from .theme import ASSETS, icon


class Cover(QWidget):
    def __init__(self, path):
        super().__init__()
        self.image = QPixmap(str(path))
        if self.image.isNull():
            raise ValueError(f"Cannot read cover image: {path}")

    def paintEvent(self, event):
        pix = self.image.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        p = QPainter(self)
        p.drawPixmap(
            (self.width() - pix.width()) // 2, (self.height() - pix.height()) // 2, pix
        )
        if QColor(_tokens(self)["background"]).lightness() < 128:
            p.fillRect(self.rect(), QColor(0, 0, 0, 204))
        p.end()


class AuthBlock(QFrame):
    submitted = Signal(dict)
    providerRequested = Signal(str)
    navigationRequested = Signal(str)

    def __init__(self, slug, *, brand="Acme Inc.", cover=None):
        super().__init__()
        kind, number = slug.split("-")
        self.signup = kind == "signup"
        self.variant = int(number)
        self.fields = {}
        self.providers = {}
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        role(self, "auth-background" if self.variant in (3, 4) else "example-card")
        scroller = QScrollArea()
        scroller.setFrameShape(QFrame.Shape.NoFrame)
        scroller.setWidgetResizable(True)
        role(scroller, "auth-scroll")
        wrapper = QWidget()
        wrap = QVBoxLayout(wrapper)
        wrap.setContentsMargins(16, 14, 16, 14)
        wrap.addStretch()
        card = panel(
            kind="auth-card" if self.variant in (1, 3, 4) else "auth-form",
            horizontal=True,
        )
        self.form_card = card
        card.layout().setSpacing(0)
        form = panel(padding=16)
        form.setMaximumWidth(390)
        card.layout().addWidget(form, 1)
        wrap.addWidget(card)
        wrap.setAlignment(card, Qt.AlignmentFlag.AlignHCenter)
        wrap.addStretch()
        self.heading = (
            "Welcome to " + brand
            if self.variant == 5
            else ("Create an account" if self.variant == 1 else "Create your account")
            if self.signup
            else "Welcome back"
            if self.variant in (3, 4)
            else "Login to your account"
        )
        self.setAccessibleName(self.heading)
        if self.variant in (2, 3):
            form.layout().addWidget(label_text(brand, "auth-brand"))
        title = label_text(self.heading, "block-heading")
        form.layout().addWidget(title)
        self.cover = None
        if self.variant in (2, 4):
            self.cover = Cover(cover or ASSETS / "block-cover.svg")
        if self.variant == 4:
            card.layout().addWidget(self.cover, 1)
        scroller.setWidget(wrapper)
        outer.addWidget(scroller, 1)
        if self.variant == 2:
            outer.addWidget(self.cover, 1)
        providers = {
            1: ["Google"],
            2: ["GitHub"],
            3: [] if self.signup else ["Apple", "Google"],
            4: ["Apple", "Google", "Meta"],
            5: ["Apple", "Google"],
        }[self.variant]
        provider_row = panel(horizontal=self.variant in (4, 5)) if providers else None
        for provider in providers:
            item = button(
                provider if self.variant == 5 else ("Continue with " + provider),
                "outline",
            )
            item.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            item.clicked.connect(partial(self._provider, provider))
            item.setAccessibleName("Continue with " + provider)
            if self.variant == 4:
                item.setText("")
            provider_row.layout().addWidget(item)
            self.providers[provider] = item
        self._icons()
        if providers and self.variant == 3:
            form.layout().addWidget(provider_row)
            form.layout().addWidget(label_text("Or continue with email", "muted"))
        fields = []
        if self.signup and self.variant in (1, 2, 3):
            fields.append(("name", "Full name", "Jane Doe"))
        fields.append(("email", "Email", "m@example.com"))
        if self.variant != 5:
            fields.append(("password", "Password", ""))
            if self.signup:
                fields.append(("confirm", "Confirm password", ""))
        self.password_row = None
        if self.signup and self.variant in (3, 4):
            self.password_row = panel(horizontal=True)
        for key, name, placeholder in fields:
            line = input_(placeholder=placeholder)
            line.setAccessibleName(name)
            label = label_text(name, "field-label")
            label.setBuddy(line)
            header = panel(label, horizontal=True)
            if key == "password" and not self.signup:
                header.layout().addStretch()
                header.layout().addWidget(
                    self._link("Forgot password?", "reset-password")
                )
            if key in ("password", "confirm"):
                line.setEchoMode(QLineEdit.EchoMode.Password)
            ReturnAction(line, self._submit)
            if self.password_row is not None and key in ("password", "confirm"):
                if key == "password":
                    form.layout().addWidget(self.password_row)
                self.password_row.layout().addWidget(panel(header, line), 1)
            else:
                form.layout().addWidget(header)
                form.layout().addWidget(line)
            self.fields[key] = line
        self.error = label_text("", "form-error")
        self.error.hide()
        form.layout().addWidget(self.error)
        self.submit = button("Create account" if self.signup else "Login")
        self.submit.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.submit.clicked.connect(self._submit)
        form.layout().addWidget(self.submit)
        if providers and self.variant != 3:
            form.layout().addWidget(provider_row)
        form.layout().addWidget(
            self._link(
                "Sign in" if self.signup else "Sign up",
                ("login-" if self.signup else "signup-") + number,
            )
        )
        if self.variant in (3, 4, 5):
            form.layout().addWidget(
                panel(
                    self._link("Terms of service", "terms"),
                    self._link("Privacy policy", "privacy"),
                    horizontal=True,
                )
            )

    def _provider(self, provider):
        self.providerRequested.emit(provider)

    def _link(self, text, target):
        link = button(text, "link", "xs")
        link.setProperty("authLink", True)
        link.clicked.connect(lambda: self.navigationRequested.emit(target))
        return link

    def _icons(self):
        for provider, item in self.providers.items():
            item.setIcon(
                icon("brand-" + provider.lower(), self.palette().windowText().color())
            )

    def _submit(self):
        values = {key: field.text() for key, field in self.fields.items()}
        invalid = next(
            (key for key, value in values.items() if not value.strip()), None
        )
        if invalid:
            msg = f"Enter {self.fields[invalid].accessibleName().lower()}."
        elif not valid_email(values["email"]):
            invalid, msg = "email", "Enter a valid email address."
        elif self.signup and "password" in values and len(values["password"]) < 8:
            invalid, msg = "password", "Use at least eight characters."
        elif "confirm" in values and values["confirm"] != values["password"]:
            invalid, msg = "confirm", "Passwords must match."
        if invalid:
            self.error.setText(msg)
            self.error.show()
            self.fields[invalid].setFocus()
            return
        self.error.hide()
        values.pop("confirm", None)
        self.submitted.emit(values)

    def resizeEvent(self, event):
        width = event.size().width()
        split = self.cover is not None and width >= 620
        if self.cover is not None:
            self.cover.setVisible(split)
        available = width // 2 if split and self.variant == 2 else width
        target = 740 if split and self.variant == 4 else 350
        self.form_card.setFixedWidth(max(1, min(target, available - 48)))
        if self.password_row is not None:
            form_width = self.form_card.width() // (
                2 if split and self.variant == 4 else 1
            )
            self.password_row.layout().setDirection(
                QBoxLayout.Direction.LeftToRight
                if form_width >= 305
                else QBoxLayout.Direction.TopToBottom
            )
        super().resizeEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "providers"):
            self._icons()
