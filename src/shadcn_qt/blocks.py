"""The public dashboard, sidebar, login and signup block inventory."""

from functools import partial

from .auth_blocks import AuthBlock
from .dashboard import Dashboard
from .sidebar_blocks import MailBlock, SettingsBlock, SidebarBlock

SIDEBARS = (
    "Grouped documentation navigation with search and version selection.",
    "Collapsible documentation groups with version selection.",
    "Documentation links nested beneath their parent pages.",
    "Floating sidebar with nested documentation links.",
    "Searchable navigation with collapsible submenus.",
    "Documentation navigation with popup submenus.",
    "Workspace navigation that collapses to an icon rail.",
    "Inset workspace with projects and secondary navigation.",
    "Nested mail navigation, message list and reading pane.",
    "Workspace navigation with a page actions popover.",
    "Collapsible file tree and changed files.",
    "Month calendar with selectable calendar groups.",
    "Settings dialog with sidebar navigation.",
    "Right-hand documentation sidebar.",
    "Workspace navigation and a secondary calendar sidebar.",
    "Sidebar below a persistent site header.",
)
BLOCKS = {
    "dashboard-01": "Dashboard with metric cards, visitor trends and a document outline."
}
BLOCKS.update({f"sidebar-{i:02}": text for i, text in enumerate(SIDEBARS, 1)})
for kind in ("login", "signup"):
    for i, layout in enumerate(
        (
            "single-column form",
            "split cover layout",
            "centered card",
            "form and image card",
            "email-only form",
        ),
        1,
    ):
        BLOCKS[f"{kind}-{i:02}"] = (
            f"{'Sign in' if kind == 'login' else 'Create an account'} with a {layout}."
        )


def block_factory(slug):
    if slug == "dashboard-01":
        return Dashboard
    if slug == "sidebar-09":
        return MailBlock
    if slug == "sidebar-13":
        return SettingsBlock
    return partial(SidebarBlock if slug.startswith("sidebar-") else AuthBlock, slug)
