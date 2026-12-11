import hmac
import hashlib
import sqlite3
import secrets
import base64
import json

from datetime import date
from urllib.parse import urlencode
from io import BytesIO

import qrcode
import streamlit as st

from database import (
    create_tables,
    add_certificate,
    get_certificate,
    get_all_certificates,
    delete_certificate,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="RPAC CONSULTANTS & ADVISORS LLP | QR Verification",
    page_icon="🔐",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# =========================================================
# COMPANY INFORMATION
# =========================================================

COMPANY_NAME = "RPAC CONSULTANTS & ADVISORS LLP"

COMPANY_LLPIN = ""

COMPANY_ADDRESS = (
    "C-39, First Floor, Lajpat Marg, Next to Crazy Coffee, "
    "Ashok Nagar, C-Scheme, Jaipur - 302001 (Raj.)"
)

COMPANY_CONTACT_NUMBER = "+919772933041"

COMPANY_EMAIL_ADDRESS = (
    "rpacadvisorsllp2606@gmail.com"
)

MANAGER_NAME = "Mr. Kaushal Jangid"

def get_app_url():
    try:
        return st.context.url
    except Exception:
        return "https://el-rera-qr-app-a5zrmgmtj4ghjvurbz9ssx.streamlit.app"


# =========================================================
# QR SECRET
# =========================================================

try:
    QR_SECRET = str(
        st.secrets.get("QR_SECRET", "")
    )
except Exception:
    QR_SECRET = ""

if not QR_SECRET:
    QR_SECRET = (
        "CHANGE_THIS_QR_SECRET_IN_STREAMLIT_SECRETS"
    )


# =========================================================
# DATABASE
# =========================================================

create_tables()


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown(
    """
    <style>

    .block-container {
        max-width: 900px;
        padding-top: 1rem;
        padding-bottom: 2rem;
    }

    header {
        visibility: hidden;
        height: 0;
    }

    .page-title {
        text-align: center;
        font-size: 1.9rem;
        font-weight: 800;
        color: #1d2939;
        margin: 8px 0 4px 0;
    }

    .page-subtitle {
        text-align: center;
        color: #667085;
        font-size: .95rem;
        margin-bottom: 18px;
    }

    .info-card {
        background: white;
        border: 1px solid #e4e7ec;
        border-radius: 14px;
        padding: 18px;
        margin: 12px 0;
        box-shadow: 0 2px 10px rgba(16,24,40,.04);
    }

    .section-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #1d2939;
        margin-bottom: 10px;
    }

    .status-badge {
        background: #ecfdf3;
        color: #027a48;
        border: 1px solid #a6f4c5;
        border-radius: 10px;
        padding: 10px;
        text-align: center;
        font-weight: 700;
        margin: 12px 0;
    }

    .footer {
        text-align: center;
        color: #98a2b3;
        font-size: .75rem;
        margin-top: 20px;
    }

    [data-testid="stImageCaption"] {
        display: none;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# HEADER
# =========================================================

def show_header(title=None, subtitle=None):

    if title:

        st.markdown(
            f'<div class="page-title">{title}</div>',
            unsafe_allow_html=True
        )

    if subtitle:

        st.markdown(
            f'<div class="page-subtitle">{subtitle}</div>',
            unsafe_allow_html=True
        )


# =========================================================
# ADMIN CREDENTIALS
# =========================================================

def get_admin_credentials():

    try:

        return (
            str(
                st.secrets["ADMIN_USERNAME"]
            ),
            str(
                st.secrets["ADMIN_PASSWORD"]
            )
        )

    except Exception:

        return None, None


# =========================================================
# ADMIN LOGIN
# =========================================================

def admin_login_page():

    show_header(
        "RPAC CONSULTANTS & ADVISORS LLP"
    )

    username, password = get_admin_credentials()

    if username is None or password is None:

        st.error(
            "Admin credentials are not configured."
        )

        st.info(
            "Please configure ADMIN_USERNAME and "
            "ADMIN_PASSWORD in Streamlit Secrets."
        )

        return

    with st.form(
        "admin_login_form"
    ):

        entered_username = st.text_input(
            "Admin Email"
        )

        entered_password = st.text_input(
            "Password",
            type="password"
        )

        login_button = st.form_submit_button(
            "🔐 Login",
            use_container_width=True
        )

    if login_button:

        username_match = hmac.compare_digest(
            entered_username.strip().lower(),
            username.strip().lower()
        )

        password_match = hmac.compare_digest(
            entered_password,
            password
        )

        if username_match and password_match:

            st.session_state[
                "admin_logged_in"
            ] = True

            st.rerun()

        else:

            st.error(
                "Invalid admin email or password."
            )


# =========================================================
# LOGOUT
# =========================================================

def logout():

    st.session_state[
        "admin_logged_in"
    ] = False

    st.rerun()


# =========================================================
# CERTIFICATE ID
# =========================================================

def generate_certificate_id():

    return (
        f"RPAC-{date.today().year}-"
        f"{secrets.token_hex(4).upper()}"
    )


# =========================================================
# SIGN QR PAYLOAD
# =========================================================

def sign_payload(payload):

    raw = json.dumps(
        payload,
        separators=(",", ":"),
        sort_keys=True
    ).encode("utf-8")

    signature = hmac.new(
        QR_SECRET.encode("utf-8"),
        raw,
        hashlib.sha256
    ).hexdigest()

    encoded = (
        base64.urlsafe_b64encode(
            raw
        )
        .decode("ascii")
        .rstrip("=")
    )

    return encoded, signature


# =========================================================
# VERIFY QR PAYLOAD
# =========================================================

def verify_signed_payload(
    encoded,
    signature
):

    try:

        padding = "=" * (
            -len(encoded) % 4
        )

        raw = base64.urlsafe_b64decode(
            (
                encoded + padding
            ).encode("ascii")
        )

        expected = hmac.new(
            QR_SECRET.encode("utf-8"),
            raw,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            expected,
            signature
        ):

            return None

        return json.loads(
            raw.decode("utf-8")
        )

    except Exception:

        return None


# =========================================================
# CREATE VERIFICATION URL
# =========================================================

def create_verification_url(certificate):

    payload = {
        "certificate_id": certificate["certificate_id"],

        "intern_name": certificate["intern_name"],
        "college_name": certificate["college_name"],
        "internship_role": certificate["internship_role"],

        "start_date": certificate["start_date"],
        "end_date": certificate["end_date"],
        "total_hours": int(certificate["total_hours"]),
        "issue_date": certificate["issue_date"],

        "company": COMPANY_NAME,
        "manager": MANAGER_NAME,
        "company_address": COMPANY_ADDRESS,
        "company_contact": COMPANY_CONTACT_NUMBER,
        "company_email": COMPANY_EMAIL_ADDRESS,
    }

    encoded, signature = sign_payload(payload)

    query = urlencode({
        "data": encoded,
        "sig": signature
    })

    return f"{get_app_url().split('?')[0]}?{query}"


# =========================================================
# GENERATE QR CODE
# =========================================================

def generate_qr_bytes(
    verification_url
):

    qr = qrcode.QRCode(
        version=None,
        error_correction=
            qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4
    )

    qr.add_data(
        verification_url
    )

    qr.make(
        fit=True
    )

    qr_image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = BytesIO()

    qr_image.save(
        buffer,
        format="PNG"
    )

    return buffer.getvalue()


# =========================================================
# INTERNSHIP STATUS
# =========================================================

def get_verification_status(
    start_date,
    end_date
):

    try:

        start = date.fromisoformat(
            start_date
        )

        end = date.fromisoformat(
            end_date
        )

        today = date.today()

        if today < start:

            return "Internship Not Started"

        if today <= end:

            return "Internship Ongoing"

        return "Internship Completed"

    except Exception:

        return "Verified"


# =========================================================
# COMPANY INFORMATION
# =========================================================

def show_company_information():

    col1, col2 = st.columns(2)

    with col1:

        st.write(
            f"**Company:** {COMPANY_NAME}"
        )

        st.write(
            f"**Managing Partner:** "
            f"{MANAGER_NAME}"
        )

        st.write(
            f"**Contact:** "
            f"{COMPANY_CONTACT_NUMBER}"
        )

    with col2:

        st.write(
            f"**Official Email:** "
            f"{COMPANY_EMAIL_ADDRESS}"
        )

        if COMPANY_LLPIN:

            st.write(
                f"**LLPIN:** "
                f"{COMPANY_LLPIN}"
            )

    st.write(
        f"**Address:** "
        f"{COMPANY_ADDRESS}"
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

def admin_dashboard():

    show_header(
        "RPAC CONSULTANTS & ADVISORS LLP",
        "Authorized Company Administration Portal"
    )

    top_left, top_right = st.columns(
        [4, 1]
    )

    with top_right:

        if st.button(
            "Logout",
            use_container_width=True
        ):

            logout()

    # =====================================================
    # CERTIFICATE FORM
    # =====================================================

    with st.form(
        "certificate_form"
    ):

        st.subheader(
            "Intern Details"
        )

        col1, col2 = st.columns(2)

        with col1:

            intern_name = st.text_input(
                "Intern Name *"
            )

            college_name = st.text_input(
                "College Name *"
            )

            internship_role = st.text_input(
                "Internship Role / Work *"
            )

            total_hours = st.number_input(
                "Total Internship Hours *",
                min_value=1,
                max_value=5000,
                value=120,
                step=1
            )

        with col2:

            start_date = st.date_input(
                "Internship Start Date *"
            )

            end_date = st.date_input(
                "Internship Completion Date *"
            )

            issue_date = st.date_input(
                "Certificate Issue Date *",
                value=date.today()
            )

        generate_button = st.form_submit_button(
            "🔳 Generate QR",
            use_container_width=True
        )

    # =====================================================
    # GENERATE QR
    # =====================================================

    if generate_button:

        # -------------------------------------------------
        # VALIDATION
        # -------------------------------------------------

        if not intern_name.strip():

            st.error(
                "Please enter the Intern Name."
            )

            return

        if not college_name.strip():

            st.error(
                "Please enter the College Name."
            )

            return

        if not internship_role.strip():

            st.error(
                "Please enter the Internship Role / Work."
            )

            return

        if end_date < start_date:

            st.error(
                "Completion Date cannot be before Start Date."
            )

            return

        # -------------------------------------------------
        # CREATE CERTIFICATE
        # -------------------------------------------------

        certificate_id = (
            generate_certificate_id()
        )

        certificate = {

            "certificate_id":
                certificate_id,

            "intern_name":
                intern_name.strip(),

            "college_name":
                college_name.strip(),

            "internship_role":
                internship_role.strip(),

            "start_date":
                start_date.isoformat(),

            "end_date":
                end_date.isoformat(),

            "total_hours":
                int(total_hours),

            "issue_date":
                issue_date.isoformat(),
        }

        # -------------------------------------------------
        # SAVE TO DATABASE
        # -------------------------------------------------

        try:

            add_certificate(
                **certificate
            )

        except sqlite3.IntegrityError:

            st.error(
                "Certificate ID already exists."
            )

            return

        # -------------------------------------------------
        # CREATE SECURE URL
        # -------------------------------------------------

        verification_url = (
            create_verification_url(
                certificate
            )
        )

        # -------------------------------------------------
        # GENERATE QR
        # -------------------------------------------------

        qr_bytes = (
            generate_qr_bytes(
                verification_url
            )
        )

        st.success(
            "QR generated successfully!"
        )

        # -------------------------------------------------
        # DISPLAY QR
        # -------------------------------------------------

        qr_left, qr_center, qr_right = st.columns(
            [1, 2, 1]
        )

        with qr_center:

            st.image(
                qr_bytes,
                width=300
            )

        # -------------------------------------------------
        # DOWNLOAD QR
        # -------------------------------------------------

        st.download_button(
            "⬇️ Download QR",
            data=qr_bytes,
            file_name=(
                f"{certificate_id}_QR.png"
            ),
            mime="image/png",
            use_container_width=True
        )

        # -------------------------------------------------
        # VERIFICATION URL
        # -------------------------------------------------

        with st.expander(
            "Show Verification URL"
        ):

            st.code(
                verification_url,
                language="text"
            )

    # =====================================================
    # COMPANY INFORMATION
    # =====================================================

    st.divider()

    st.subheader(
        "Company Information"
    )

    st.markdown(
        '<div class="info-card">',
        unsafe_allow_html=True
    )

    show_company_information()

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

    # =====================================================
    # GENERATED CERTIFICATES
    # =====================================================

    st.divider()

    st.subheader("Generated Certificates")

    records = get_all_certificates()

    if records:

        display_records = []

        for record in records:
            display_records.append({
                "Certificate ID": record["certificate_id"],
                "Intern Name": record["intern_name"],
                "College": record["college_name"],
                "Role": record["internship_role"],
                "Start Date": record["start_date"],
                "End Date": record["end_date"],
                "Hours": record["total_hours"],
                "Issue Date": record["issue_date"],
            })

        st.dataframe(
            display_records,
            use_container_width=True,
            hide_index=True
        )

        # DELETE CERTIFICATE OPTION
        st.divider()
        st.subheader("Delete Certificate")

        certificate_ids = [
            record["certificate_id"]
            for record in records
        ]

        selected_id = st.selectbox(
            "Select Certificate ID to Delete",
            certificate_ids,
            key="delete_certificate_select"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to permanently delete this certificate.",
            key="confirm_delete_checkbox"
        )

        if st.button(
            "🗑️ Delete Certificate",
            use_container_width=True,
            type="primary"
        ):

            if not confirm_delete:
                st.warning(
                    "Please confirm before deleting the certificate."
                )

            else:
                deleted = delete_certificate(selected_id)

                if deleted:
                    st.success(
                        f"Certificate {selected_id} deleted successfully!"
                    )

                    st.rerun()

                else:
                    st.error(
                        "Certificate could not be deleted."
                    )

    else:

        st.info(
            "No certificates have been generated yet."
        )

    st.markdown(
        '<div class="footer">'
        'EL Rera • Official Certificate Verification'
        '</div>',
        unsafe_allow_html=True
    )


# =========================================================
# PUBLIC CERTIFICATE VERIFICATION
# =========================================================

def public_verification_page(
    certificate_id=None,
    signed_payload=None
):

    show_header(
        "Certificate Verification",
        "Official internship certificate verification"
    )

    certificate = None

    # -----------------------------------------------------
    # DATABASE LOOKUP
    # -----------------------------------------------------

    if certificate_id:

        certificate = get_certificate(
            certificate_id
        )


    # -----------------------------------------------------
    # INVALID CERTIFICATE
    # -----------------------------------------------------

    if certificate is None:

        st.error(
            "Certificate Not Found"
        )

        st.write(
            "This QR code is invalid, incomplete, "
            "or the certificate could not be verified."
        )

        st.markdown(
            '<div class="footer">'
            'EL Rera • Official Certificate Verification'
            '</div>',
            unsafe_allow_html=True
        )

        return

    # =====================================================
    # STATUS
    # =====================================================

    status = get_verification_status(
        certificate["start_date"],
        certificate["end_date"]
    )

    # =====================================================
    # STUDENT / INTERN INFORMATION
    # =====================================================

    st.markdown(
        '<div class="info-card">',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-title">'
        'Student / Intern Information'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.write(
            f"**Student / Intern Name:** "
            f"{certificate['intern_name']}"
        )

        st.write(
            f"**College Name:** "
            f"{certificate['college_name']}"
        )

        st.write(
            f"**Internship Role:** "
            f"{certificate['internship_role']}"
        )

        st.write(
            f"**Certificate ID:** "
            f"{certificate['certificate_id']}"
        )

    with col2:

        st.write(
            f"**Start Date:** "
            f"{certificate['start_date']}"
        )

        st.write(
            f"**Completion Date:** "
            f"{certificate['end_date']}"
        )

        st.write(
            f"**Total Internship Hours:** "
            f"{certificate['total_hours']}"
        )

        if certificate.get(
            "issue_date"
        ):

            st.write(
                f"**Certificate Issue Date:** "
                f"{certificate['issue_date']}"
            )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

    # =====================================================
    # VERIFICATION STATUS
    # =====================================================

    st.markdown(
        f'<div class="status-badge">'
        f'✓ Verification Status: {status}'
        f'</div>',
        unsafe_allow_html=True
    )

    # =====================================================
    # COMPANY INFORMATION
    # =====================================================

    st.markdown(
        '<div class="info-card">',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-title">'
        'Company Information'
        '</div>',
        unsafe_allow_html=True
    )

    # -----------------------------------------------------
    # COMPANY DATA FROM QR PAYLOAD
    # -----------------------------------------------------

    st.write(
        f"**Company:** "
        f"{certificate.get('company', COMPANY_NAME)}"
    )

    st.write(
        f"**Managing Partner:** "
        f"{certificate.get('manager', MANAGER_NAME)}"
    )

    st.write(
        f"**Contact:** "
        f"{certificate.get('company_contact', COMPANY_CONTACT_NUMBER)}"
    )

    st.write(
        f"**Official Email:** "
        f"{certificate.get('company_email', COMPANY_EMAIL_ADDRESS)}"
    )

    st.write(
        f"**Address:** "
        f"{certificate.get('company_address', COMPANY_ADDRESS)}"
    )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

    # =====================================================
    # FOOTER
    # =====================================================

    st.caption(
        "Verified through the official EL Rera certificate system."
    )

    st.markdown(
        '<div class="footer">'
        'EL Rera • Official Certificate Verification'
        '</div>',
        unsafe_allow_html=True
    )


# =========================================================
# READ URL PARAMETERS
# =========================================================

params = st.query_params

encoded_data = params.get(
    "data"
)

signature = params.get(
    "sig"
)

old_certificate_id = params.get(
    "certificate_id"
)


# =========================================================
# SECURE QR VERIFICATION
# =========================================================

if encoded_data and signature:

    payload = verify_signed_payload(
        encoded_data,
        signature
    )

    if payload:

        public_verification_page(
            certificate_id=payload.get(
                "certificate_id"
            ),
            signed_payload=payload
        )

    else:

        public_verification_page()

    st.stop()


# =========================================================
# OLD QR FORMAT SUPPORT
# =========================================================

if old_certificate_id:

    public_verification_page(
        certificate_id=old_certificate_id.strip()
    )

    st.stop()


# =========================================================
# MAIN APP ROUTING
# =========================================================

if st.session_state.get(
    "admin_logged_in",
    False
):

    admin_dashboard()

else:

    admin_login_page()