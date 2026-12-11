"""Script to generate professional diagrams and compile a complete .docx report for FDMS."""
import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS_DIR = os.path.join(OUTPUT_DIR, "docs_assets")
os.makedirs(DIAGRAMS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. DIAGRAM GENERATION
# ---------------------------------------------------------------------------

def create_architecture_diagram():
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    # Title
    ax.text(5, 8.1, "Food Delivery Management System (FDMS)\nThree-Tier Layered Architecture",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#1a252f")

    # Layers
    layers = [
        ("Layer 1: Presentation Layer (Web Client & UI Routing)", 5.6, 2.0, "#2980b9", "#ebf5fb", [
            "Customer Views: Browse Restaurants, Food Menus, Cart & Checkout, Order Status Tracker",
            "Restaurant Admin Views: Live Orders Kanban Board, Menu CRUD, Store Settings, Rider Management",
            "Delivery Rider Views: Available Pickups, Active Delivery Navigator, Cash Settlement",
            "HTTP Controllers & CSRF Middleware: Flask Blueprints, Jinja2 Templates, Helpers"
        ]),
        ("Layer 2: Business Logic Layer (Domain Services & Rule Engine)", 3.1, 2.0, "#27ae60", "#eafaf1", [
            "AuthService: Salted PBKDF2-SHA256 Password Security, Session Authorization, Access Control",
            "OrderService: Finite State Machine Transitions, Concurrency Locks, Business Rules",
            "CartService: Line-item Total Calculations, Minimum Order Enforcement, Multi-Store Prevention",
            "MenuService & RestaurantService: Catalog Invariant Checks, Ownership Verification",
            "DeliveryService: Single-Rider Assignment Atomic Locks, Delivery State Validation"
        ]),
        ("Layer 3: Data Access Layer (Persistence & Transaction Management)", 0.6, 2.0, "#8e44ad", "#f4ecf7", [
            "Repositories: UserRepository, RestaurantRepository, MenuRepository, OrderRepository, DeliveryRepository",
            "Database Engine: SQLite with Write-Ahead Logging (WAL) Mode, PRAGMA foreign_keys = ON",
            "Transaction Manager: Atomic 'BEGIN IMMEDIATE' Blocks, Row Snapshots (Order Items Price Preservation)"
        ])
    ]

    for title, y_pos, height, border_col, fill_col, bullets in layers:
        rect = patches.FancyBboxPatch((0.5, y_pos), 9.0, height, boxstyle="round,pad=0.15",
                                      edgecolor=border_col, facecolor=fill_col, linewidth=2.0)
        ax.add_patch(rect)
        ax.text(0.8, y_pos + height - 0.35, title, fontsize=11, fontweight="bold", color=border_col)
        for i, bullet in enumerate(bullets):
            ax.text(1.0, y_pos + height - 0.75 - (i * 0.30), f"•  {bullet}", fontsize=8.5, color="#2c3e50")

    # Connecting arrows
    ax.annotate("", xy=(5.0, 5.6), xytext=(5.0, 5.1),
                arrowprops=dict(arrowstyle="<->", color="#34495e", lw=2.5))
    ax.text(5.2, 5.35, "Domain Calls / Model Payloads", fontsize=8.5, fontstyle="italic", color="#34495e")

    ax.annotate("", xy=(5.0, 3.1), xytext=(5.0, 2.6),
                arrowprops=dict(arrowstyle="<->", color="#34495e", lw=2.5))
    ax.text(5.2, 2.85, "Repository Operations / Atomic SQL Transactions", fontsize=8.5, fontstyle="italic", color="#34495e")

    path = os.path.join(DIAGRAMS_DIR, "architecture_diagram.png")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return path


def create_state_machine_diagram():
    fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    ax.text(6, 5.5, "Order Lifecycle Finite State Machine (Workflow & Roles)",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#1a252f")

    # Main linear flow
    states = [
        ("Pending", 1.2, 3.2, "#e67e22", "#fdf2e9", "Order Placed\nby Customer"),
        ("Accepted", 3.2, 3.2, "#2980b9", "#ebf5fb", "Admin Accepts\nOrder"),
        ("Preparing", 5.2, 3.2, "#f39c12", "#fef9e7", "Kitchen Cooking\nFood"),
        ("Ready for Pickup", 7.2, 3.2, "#8e44ad", "#f4ecf7", "Awaiting Rider\nAssignment"),
        ("Out for Delivery", 9.2, 3.2, "#d35400", "#fbeee6", "Rider In Transit\nwith Food"),
        ("Delivered", 11.2, 3.2, "#27ae60", "#eafaf1", "Delivered & Cash\nCollected (Paid)")
    ]

    for name, x, y, border, fill, desc in states:
        box = patches.FancyBboxPatch((x - 0.75, y - 0.5), 1.5, 1.0, boxstyle="round,pad=0.1",
                                     edgecolor=border, facecolor=fill, linewidth=2)
        ax.add_patch(box)
        ax.text(x, y + 0.15, name, ha="center", va="center", fontsize=8.5, fontweight="bold", color=border)
        ax.text(x, y - 0.25, desc, ha="center", va="center", fontsize=6.8, color="#555")

    # Arrows between main steps
    for i in range(len(states) - 1):
        x1 = states[i][1] + 0.8
        x2 = states[i+1][1] - 0.8
        ax.annotate("", xy=(x2, 3.2), xytext=(x1, 3.2),
                    arrowprops=dict(arrowstyle="->", color="#2c3e50", lw=2))

    # Terminal Failure states (Rejected & Cancelled)
    rej_box = patches.FancyBboxPatch((1.8, 1.0), 1.6, 0.8, boxstyle="round,pad=0.1",
                                     edgecolor="#c0392b", facecolor="#fadbd8", linewidth=1.8)
    ax.add_patch(rej_box)
    ax.text(2.6, 1.4, "Rejected\n(Admin Rejection)", ha="center", va="center", fontsize=8, fontweight="bold", color="#922b21")

    canc_box = patches.FancyBboxPatch((4.8, 1.0), 1.6, 0.8, boxstyle="round,pad=0.1",
                                      edgecolor="#7f8c8d", facecolor="#eaecee", linewidth=1.8)
    ax.add_patch(canc_box)
    ax.text(5.6, 1.4, "Cancelled\n(Customer/Admin)", ha="center", va="center", fontsize=8, fontweight="bold", color="#34495e")

    # Failure arrows
    ax.annotate("", xy=(2.6, 1.8), xytext=(1.2, 2.7),
                arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.5, linestyle="dashed"))
    ax.annotate("", xy=(5.2, 1.8), xytext=(1.4, 2.7),
                arrowprops=dict(arrowstyle="->", color="#7f8c8d", lw=1.5, linestyle="dashed"))
    ax.annotate("", xy=(5.6, 1.8), xytext=(3.2, 2.7),
                arrowprops=dict(arrowstyle="->", color="#7f8c8d", lw=1.5, linestyle="dashed"))

    path = os.path.join(DIAGRAMS_DIR, "state_machine_diagram.png")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return path


def create_erd_diagram():
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8)
    ax.axis("off")

    ax.text(5, 7.6, "Entity-Relationship Diagram (ERD)",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#1a252f")

    tables = [
        ("USERS", 1.8, 5.2, "#2980b9", [
            "PK  user_id (INT)",
            "FK  restaurant_id (INT)",
            "    name (VARCHAR)",
            "UK  email (VARCHAR)",
            "    password_hash",
            "    role (cust/adm/rider)",
            "    phone, address"
        ]),
        ("RESTAURANTS", 5.0, 5.2, "#e67e22", [
            "PK  restaurant_id (INT)",
            "    name (VARCHAR)",
            "    address, phone",
            "    delivery_fee (REAL)",
            "    min_order (REAL)",
            "    is_open (BOOLEAN)"
        ]),
        ("MENU_ITEMS", 8.2, 5.2, "#27ae60", [
            "PK  item_id (INT)",
            "FK  restaurant_id (INT)",
            "    name (VARCHAR)",
            "    category, description",
            "    price (REAL)",
            "    available (INT)"
        ]),
        ("ORDERS", 5.0, 2.2, "#8e44ad", [
            "PK  order_id (INT)",
            "FK  customer_id (INT)",
            "FK  restaurant_id (INT)",
            "    subtotal, fee, total",
            "    status (ENUM)",
            "    delivery_address, phone",
            "    created_at, updated_at"
        ]),
        ("ORDER_ITEMS", 8.2, 2.2, "#16a085", [
            "PK  order_item_id (INT)",
            "FK  order_id (INT)",
            "FK  item_id (INT)",
            "    item_name (SNAPSHOT)",
            "    quantity (INT)",
            "    price (SNAPSHOT)"
        ]),
        ("DELIVERIES & PAYMENTS", 1.8, 2.2, "#d35400", [
            "PK  delivery_id / payment_id",
            "FK  order_id (INT)",
            "FK  rider_id (INT)",
            "    status (Assigned/Out/Deliv)",
            "    amount, method, paid_at"
        ])
    ]

    for name, x, y, border, fields in tables:
        w, h = 2.4, 2.0
        rect = patches.FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.08",
                                      edgecolor=border, facecolor="#ffffff", linewidth=1.8)
        ax.add_patch(rect)
        hdr = patches.Rectangle((x - w/2, y + h/2 - 0.4), w, 0.4, facecolor=border)
        ax.add_patch(hdr)
        ax.text(x, y + h/2 - 0.2, name, ha="center", va="center", color="#ffffff", fontweight="bold", fontsize=9)
        for idx, f in enumerate(fields):
            col = "#c0392b" if "PK" in f else ("#2980b9" if "FK" in f else "#2c3e50")
            ax.text(x - w/2 + 0.12, y + h/2 - 0.62 - (idx * 0.22), f, fontsize=7.2, color=col)

    # Relationship connectors
    ax.annotate("", xy=(5.0, 4.2), xytext=(5.0, 3.2), arrowprops=dict(arrowstyle="<->", color="#34495e", lw=1.8))
    ax.text(5.15, 3.7, "1 : M", fontsize=8, fontweight="bold", color="#34495e")

    ax.annotate("", xy=(3.0, 5.2), xytext=(3.8, 5.2), arrowprops=dict(arrowstyle="<->", color="#34495e", lw=1.8))
    ax.text(3.3, 5.35, "M : 1", fontsize=8, fontweight="bold", color="#34495e")

    ax.annotate("", xy=(6.2, 5.2), xytext=(7.0, 5.2), arrowprops=dict(arrowstyle="<->", color="#34495e", lw=1.8))
    ax.text(6.4, 5.35, "1 : M", fontsize=8, fontweight="bold", color="#34495e")

    ax.annotate("", xy=(6.2, 2.2), xytext=(7.0, 2.2), arrowprops=dict(arrowstyle="<->", color="#34495e", lw=1.8))
    ax.text(6.4, 2.35, "1 : M", fontsize=8, fontweight="bold", color="#34495e")

    ax.annotate("", xy=(3.8, 2.2), xytext=(3.0, 2.2), arrowprops=dict(arrowstyle="<->", color="#34495e", lw=1.8))
    ax.text(3.3, 2.35, "1 : 1", fontsize=8, fontweight="bold", color="#34495e")

    path = os.path.join(DIAGRAMS_DIR, "erd_diagram.png")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return path


def create_use_case_diagram():
    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.5)
    ax.axis("off")

    ax.text(5, 7.1, "Use Case Diagram (System Actors & Functional Boundaries)",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#1a252f")

    # Boundary box
    box = patches.FancyBboxPatch((2.2, 0.4), 5.6, 6.2, boxstyle="round,pad=0.15",
                                 edgecolor="#7f8c8d", facecolor="#fafafa", linewidth=1.5, linestyle="--")
    ax.add_patch(box)
    ax.text(5.0, 6.35, "Food Delivery Management System", ha="center", fontsize=10, fontweight="bold", color="#7f8c8d")

    # Actors
    actors = [
        ("Customer", 1.0, 4.8, "#2980b9"),
        ("Restaurant Admin", 1.0, 1.8, "#e67e22"),
        ("Delivery Rider", 9.0, 3.3, "#27ae60")
    ]
    for role, x, y, col in actors:
        ax.plot(x, y + 0.35, "o", color=col, markersize=14)
        ax.plot([x, x], [y + 0.22, y - 0.15], color=col, lw=2.5)
        ax.plot([x - 0.25, x + 0.25], [y + 0.05, y + 0.05], color=col, lw=2.5)
        ax.plot([x, x - 0.2], [y - 0.15, y - 0.4], color=col, lw=2.5)
        ax.plot([x, x + 0.2], [y - 0.15, y - 0.4], color=col, lw=2.5)
        ax.text(x, y - 0.65, role, ha="center", fontsize=8.5, fontweight="bold", color=col)

    # Use Cases (Ovals)
    use_cases = [
        ("Browse Menus & Filter", 5.0, 5.7),
        ("Manage Cart & Totals", 5.0, 5.0),
        ("Place Delivery Order", 5.0, 4.3),
        ("Track Real-Time Status", 5.0, 3.6),
        ("Accept / Reject Orders", 5.0, 2.9),
        ("Manage Menu Items", 5.0, 2.2),
        ("Accept Delivery Assignment", 5.0, 1.5),
        ("Confirm Delivery & Cash", 5.0, 0.8)
    ]
    for text, cx, cy in use_cases:
        oval = patches.Ellipse((cx, cy), 3.0, 0.55, edgecolor="#34495e", facecolor="#ffffff", linewidth=1.2)
        ax.add_patch(oval)
        ax.text(cx, cy, text, ha="center", va="center", fontsize=7.8, color="#2c3e50")

    # Actor Connections
    lines = [
        ((1.2, 4.8), (3.5, 5.7)),
        ((1.2, 4.8), (3.5, 5.0)),
        ((1.2, 4.8), (3.5, 4.3)),
        ((1.2, 4.8), (3.5, 3.6)),
        ((1.2, 1.8), (3.5, 2.9)),
        ((1.2, 1.8), (3.5, 2.2)),
        ((8.8, 3.3), (6.5, 3.6)),
        ((8.8, 3.3), (6.5, 1.5)),
        ((8.8, 3.3), (6.5, 0.8))
    ]
    for p1, p2 in lines:
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#7f8c8d", lw=1.2)

    path = os.path.join(DIAGRAMS_DIR, "use_case_diagram.png")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return path


def create_sequence_diagram():
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    ax.text(5, 8.1, "Sequence Diagram: Customer Checkout & Order Processing",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#1a252f")

    cols = [
        ("Customer", 1.2),
        ("Presentation Layer\n(customer_dashboard)", 3.6),
        ("OrderService\n(Business Layer)", 6.2),
        ("Database / Repos\n(Data Access Layer)", 8.8)
    ]

    for label, x in cols:
        box = patches.FancyBboxPatch((x - 0.9, 7.1), 1.8, 0.65, boxstyle="round,pad=0.08",
                                     edgecolor="#2c3e50", facecolor="#ecf0f1", linewidth=1.5)
        ax.add_patch(box)
        ax.text(x, 7.42, label, ha="center", va="center", fontsize=7.8, fontweight="bold", color="#2c3e50")
        ax.plot([x, x], [7.1, 0.4], color="#bdc3c7", lw=1.2, linestyle="--")

    # Sequence steps
    steps = [
        (1.2, 3.6, 6.6, "1. POST /checkout (Address, Phone, Notes)", "->", "#2980b9"),
        (3.6, 6.2, 5.9, "2. place_order(user, cart, address, phone)", "->", "#27ae60"),
        (6.2, 6.2, 5.3, "3. validate(cart, min_order, store_status)", "self", "#e67e22"),
        (6.2, 8.8, 4.6, "4. BEGIN IMMEDIATE TX", "->", "#8e44ad"),
        (6.2, 8.8, 4.0, "5. INSERT orders & INSERT order_items", "->", "#8e44ad"),
        (6.2, 8.8, 3.4, "6. INSERT payments (Cash on Delivery)", "->", "#8e44ad"),
        (6.2, 8.8, 2.8, "7. COMMIT TX", "->", "#8e44ad"),
        (6.2, 3.6, 2.1, "8. return order_id", "-->", "#27ae60"),
        (3.6, 1.2, 1.4, "9. 302 Redirect -> /orders/{order_id}", "-->", "#2980b9"),
        (1.2, 3.6, 0.7, "10. GET /orders/{order_id} (Live Tracker)", "->", "#2980b9")
    ]

    for x1, x2, y, txt, arrow_style, col in steps:
        if arrow_style == "self":
            ax.plot([x1, x1 + 0.8, x1 + 0.8, x1], [y + 0.15, y + 0.15, y - 0.15, y - 0.15], color=col, lw=1.5)
            ax.annotate("", xy=(x1, y - 0.15), xytext=(x1 + 0.1, y - 0.15), arrowprops=dict(arrowstyle="->", color=col, lw=1.5))
            ax.text(x1 + 0.9, y, txt, va="center", fontsize=7.2, color=col, fontweight="bold")
        else:
            ls = "--" if "--" in arrow_style else "-"
            ax.annotate("", xy=(x2, y), xytext=(x1, y),
                        arrowprops=dict(arrowstyle="->", color=col, lw=1.5, linestyle=ls))
            mid_x = (x1 + x2) / 2
            ax.text(mid_x, y + 0.14, txt, ha="center", va="bottom", fontsize=7.2, color=col, fontweight="bold")

    path = os.path.join(DIAGRAMS_DIR, "sequence_diagram.png")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return path

# ---------------------------------------------------------------------------
# 2. WORD DOCUMENT BUILDER
# ---------------------------------------------------------------------------

def style_table(table, col_widths, headers, data):
    # Set headers
    hdr_cells = table.rows[0].cells
    for i, title in enumerate(headers):
        hdr_cells[i].text = title
        hdr_cells[i].paragraphs[0].runs[0].font.bold = True
        hdr_cells[i].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        # Background color
        shading = parse_xml(r'<w:shd {} w:fill="2C3E50"/>'.format(nsdecls('w')))
        hdr_cells[i]._tc.get_or_add_tcPr().append(shading)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    # Fill data
    for row_idx, row_data in enumerate(data):
        row_cells = table.add_row().cells
        bg_col = "F8F9F9" if row_idx % 2 == 1 else "FFFFFF"
        for i, val in enumerate(row_data):
            row_cells[i].text = str(val)
            shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_col}"/>')
            row_cells[i]._tc.get_or_add_tcPr().append(shading)
            row_cells[i].paragraphs[0].runs[0].font.size = Pt(9.5)

    # Set widths
    for row in table.rows:
        for i, w in enumerate(col_widths):
            row.cells[i].width = Inches(w)


def generate_word_document():
    doc = Document()

    # Page Margins
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Cover Title
    title = doc.add_heading(level=0)
    run_title = title.add_run("Food Delivery Management System (FDMS)")
    run_title.font.name = "Segoe UI"
    run_title.font.size = Pt(24)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(41, 128, 185)

    subtitle = doc.add_paragraph()
    sub_run = subtitle.add_run("Software Design & Architecture (SDA) Comprehensive Project Report")
    sub_run.font.name = "Segoe UI"
    sub_run.font.size = Pt(13)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(127, 140, 141)

    doc.add_paragraph("—" * 55)

    # Project Info Box
    p_meta = doc.add_paragraph()
    p_meta.add_run("Course: ").bold = True
    p_meta.add_run("Software Design & Architecture (SDA)\n")
    p_meta.add_run("System Architecture: ").bold = True
    p_meta.add_run("Three-Tier Layered Architecture (Presentation, Business Logic, Data Access)\n")
    p_meta.add_run("Technology Stack: ").bold = True
    p_meta.add_run("Python 3.12, Flask, SQLite3, Jinja2, HTML5/CSS3, PBKDF2 Hashing\n")
    p_meta.add_run("Status: ").bold = True
    p_meta.add_run("Fully Functional & Verified (37 Automated Tests Passing)\n")

    doc.add_heading("1. Executive Summary & Problem Statement", level=1)
    doc.add_paragraph(
        "Traditional food ordering workflows frequently suffer from fragmented communication between patrons and "
        "restaurant staff, manual ordering mistakes, lack of transparent order status tracking, and suboptimal rider coordination. "
        "The Food Delivery Management System (FDMS) is an enterprise-grade desktop/web application engineered with strict "
        "Separation of Concerns (SoC) using a Three-Tier Layered Architecture."
    )
    doc.add_paragraph(
        "The system seamlessly coordinates three primary user roles: Customers (who browse menus, manage carts, place orders, and track lifecycles), "
        "Restaurant Admins (who control catalogs, oversee incoming orders, and manage kitchen status), and Delivery Riders (who accept deliveries, "
        "execute pickups, and confirm deliveries with cash settlement)."
    )

    # --- Section 2: Architecture ---
    doc.add_heading("2. System Architecture: Three-Tier Layered Pattern", level=1)
    doc.add_paragraph(
        "FDMS is structured into three discrete layers where each layer is strictly isolated, testable, and communicates "
        "through defined interfaces without circular dependencies."
    )
    arch_img = create_architecture_diagram()
    doc.add_picture(arch_img, width=Inches(6.4))
    doc.add_paragraph("Figure 1: FDMS Three-Tier Layered Architecture Decomposition", style="Caption")

    doc.add_paragraph(
        "1. Presentation Layer (presentation/): Renders dynamic HTML templates, manages session cookies, and handles HTTP routing. "
        "It contains zero database access code and zero arithmetic rules.\n"
        "2. Business Logic Layer (business/): The core domain engine containing service objects (AuthService, OrderService, CartService, etc.). "
        "It enforces invariants like minimum order amounts, catalog availability, and valid order status transitions.\n"
        "3. Data Access Layer (data_access/): Encapsulates all relational persistence using SQLite. Repositories map raw database records into "
        "typed domain models and run inside atomic transaction contexts."
    )

    # --- Section 3: Live System Screenshots ---
    doc.add_heading("3. Operational System Interface & Screenshots", level=1)
    doc.add_paragraph(
        "The following screenshots illustrate the live, working system running locally on http://127.0.0.1:5000, "
        "demonstrating synchronized interactions between the Restaurant Admin Dashboard and the Delivery Rider Portal."
    )

    # Embed User Screenshots
    screenshot_1 = r"C:\Users\Asad Ur Rehman\.gemini\antigravity\brain\729c9075-7db2-4648-b074-fd00ab99b1d9\.user_uploaded\media_1795178056093_a9df27f7.png"
    screenshot_2 = r"C:\Users\Asad Ur Rehman\.gemini\antigravity\brain\729c9075-7db2-4648-b074-fd00ab99b1d9\.user_uploaded\media_1795178062574_49f43990.png"

    if os.path.exists(screenshot_1):
        doc.add_picture(screenshot_1, width=Inches(6.4))
        doc.add_paragraph("Figure 2: Real-Time Dual Interface — Restaurant Admin (Left) & Delivery Rider (Right)", style="Caption")

    if os.path.exists(screenshot_2):
        doc.add_picture(screenshot_2, width=Inches(6.4))
        doc.add_paragraph("Figure 3: Restaurant Admin Orders Dashboard with Real-Time Metric Tiles", style="Caption")

    # --- Section 4: Workflow & State Machine ---
    doc.add_heading("4. Order Processing Workflow & Finite State Machine", level=1)
    doc.add_paragraph(
        "To ensure transactional integrity, orders cannot skip steps or be modified by unauthorized actors. "
        "The state machine enforces the valid lifecycle transitions shown below:"
    )
    sm_img = create_state_machine_diagram()
    doc.add_picture(sm_img, width=Inches(6.4))
    doc.add_paragraph("Figure 4: Order Lifecycle Finite State Machine Diagram", style="Caption")

    # Table of Status Permissions
    doc.add_paragraph("Role-Based Status Transition Matrix:")
    t1 = doc.add_table(rows=1, cols=4)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table(
        t1,
        [1.3, 1.4, 1.5, 2.2],
        ["Current State", "Next State", "Allowed Actor", "Operational Side Effect"],
        [
            ["Pending", "Accepted", "Admin", "Food order queued for kitchen preparation."],
            ["Pending", "Rejected", "Admin", "Order rejected; payment & delivery cancelled."],
            ["Pending", "Cancelled", "Customer", "Customer cancelled before preparation began."],
            ["Accepted", "Preparing", "Admin", "Kitchen staff actively preparing the food."],
            ["Preparing", "Ready for Pickup", "Admin", "Delivery record automatically spawned as Unassigned."],
            ["Ready for Pickup", "Out for Delivery", "Rider", "Rider claims order and picks up food package."],
            ["Out for Delivery", "Delivered", "Rider", "Order complete; Cash on Delivery marked as 'Paid'."]
        ]
    )

    # --- Section 5: Sequence Diagram ---
    doc.add_heading("5. Dynamic Interaction: Sequence Diagram", level=1)
    doc.add_paragraph(
        "The following sequence diagram details the end-to-end request flow when a customer initiates checkout. "
        "Notice how the request passes from Presentation through Business validation to atomic Data Access persistence."
    )
    seq_img = create_sequence_diagram()
    doc.add_picture(seq_img, width=Inches(6.4))
    doc.add_paragraph("Figure 5: Sequence Diagram for Customer Order Placement and Processing", style="Caption")

    # --- Section 6: Use Case Diagram ---
    doc.add_heading("6. System Boundaries: Use Case Diagram", level=1)
    doc.add_paragraph(
        "The Use Case diagram visualizes the boundaries of the system and details the interactions of the three primary actors "
        "(Customer, Restaurant Admin, Delivery Rider)."
    )
    uc_img = create_use_case_diagram()
    doc.add_picture(uc_img, width=Inches(6.4))
    doc.add_paragraph("Figure 6: System Use Case Diagram with Role Responsibilities", style="Caption")

    # --- Section 7: Entity-Relationship Diagram ---
    doc.add_heading("7. Database Architecture: Entity-Relationship Diagram (ERD)", level=1)
    doc.add_paragraph(
        "FDMS employs a normalized SQLite relational schema. To preserve historical financial integrity, order items store an "
        "immutable snapshot of item names and prices at the moment of order creation, insulating historical receipts against future menu price updates."
    )
    erd_img = create_erd_diagram()
    doc.add_picture(erd_img, width=Inches(6.4))
    doc.add_paragraph("Figure 7: Relational Entity-Relationship Diagram (ERD)", style="Caption")

    # --- Section 8: Non-Functional Requirements ---
    doc.add_heading("8. Non-Functional Requirements & Engineering Compliance", level=1)
    t2 = doc.add_table(rows=1, cols=3)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table(
        t2,
        [1.6, 2.4, 2.4],
        ["Requirement", "Engineering Implementation", "Codebase Verification"],
        [
            ["Security", "Salted PBKDF2-SHA256 password hashing (100k rounds); CSRF protection on state-changing POST requests.", "business/auth_service.py\npresentation/helpers.py"],
            ["Reliability & Consistency", "All order creation and status changes run inside BEGIN IMMEDIATE atomic transactions to eliminate race conditions.", "business/order_service.py\ndata_access/database.py"],
            ["Maintainability", "Clean three-tier separation. Zero SQL in controllers, zero HTML in business services.", "container.py (Composition Root)"],
            ["Historical Auditability", "Order items snapshot item name and unit price at checkout time.", "tests/test_orders.py:test_order_keeps_price_after_menu_change"],
            ["Quality Assurance", "Automated test suite with 37 tests covering authentication, cart mathematics, and HTTP controllers.", "python -m unittest discover tests (100% Pass)"]
        ]
    )

    # --- Section 9: Future Production Roadmap ---
    doc.add_heading("9. Commercial Production Roadmap (Scaling to Real Restaurants)", level=1)
    doc.add_paragraph(
        "To scale the FDMS system to support high-volume commercial food delivery operations (comparable to UberEats, Foodpanda, or DoorDash), "
        "the following architectural expansions are recommended:"
    )

    improvements = [
        ("1. Real-Time Geolocation & Live Map Tracking",
         "Implement WebSockets (Flask-SocketIO / FastAPI) to stream rider GPS coordinates every 5 seconds. "
         "Embed Mapbox GL JS on the customer tracking view to render animated delivery routes."),
        ("2. Digital Payment Gateway Integration",
         "Integrate Stripe, PayPal, JazzCash, or EasyPaisa APIs with webhook listeners. Implement idempotency keys "
         "at checkout to prevent duplicate charges during network dropouts."),
        ("3. Kitchen Display System (KDS) & Thermal Printing",
         "Integrate standard ESC/POS thermal receipt printers (network/Bluetooth) to auto-print order tickets directly in the kitchen "
         "upon order acceptance."),
        ("4. Automated Dispatch & Intelligent Rider Allocation",
         "Replace manual order claiming with an automated dispatch algorithm (Hungarian algorithm / VRP solver) "
         "factoring in prep time, rider distance, and multi-order batching."),
        ("5. Push & SMS Notifications",
         "Connect Twilio or Firebase Cloud Messaging (FCM) to trigger instant SMS alerts and mobile notifications when status changes."),
        ("6. Multi-Branch & Multi-Tenant Inventory Control",
         "Support restaurant chains with multiple branches, regional menus, and recipe-level inventory depletion."),
        ("7. High-Availability Cloud Infrastructure",
         "Migrate to PostgreSQL with connection pooling, Redis for caching, Celery for asynchronous background jobs, "
         "and Docker containerization deployed on Kubernetes.")
    ]

    for title_txt, body_txt in improvements:
        p = doc.add_paragraph()
        r = p.add_run(f"• {title_txt}: ")
        r.bold = True
        r.font.color.rgb = RGBColor(41, 128, 185)
        p.add_run(body_txt)

    # Save Document
    target_path = os.path.join(OUTPUT_DIR, "Food_Delivery_Management_System_Documentation.docx")
    doc.save(target_path)
    print(f"Report generated successfully at: {target_path}")
    return target_path


if __name__ == "__main__":
    generate_word_document()
