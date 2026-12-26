"""Scoped visual treatment for the authenticated collection workspace."""
import html

STYLE = '''<style>
.stApp{background:#f5f5f7;color:#29272d;color-scheme:light;font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;--text-color:#29272d;--background-color:#f5f5f7;--secondary-background-color:#fff;--primary-color:#765c49}
[data-testid="stHeader"]{background:#f5f5f7ee;color:#29272d}
[data-testid="stMainBlockContainer"]{max-width:1440px;padding:4rem 2.5rem 4rem}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] label,[data-testid="stMain"] p{color:#29272d}
[data-testid="stMain"] [data-testid="stCaptionContainer"] p{color:#77727c}
[data-testid="stMain"] [data-testid="stVerticalBlock"][data-test-wrap]{background:#fff;border:1px solid #e6e4e9;border-radius:12px;box-shadow:0 2px 4px #24212a03}
[data-testid="stMain"] button:not([kind="primary"]):not([kind="primaryFormSubmit"]){background:#fff;color:#443d49;border-color:#ddd8e1}
[data-testid="stMain"] button:hover{border-color:#a7876d;box-shadow:0 2px 7px #44332210}
[data-testid="stSidebar"]{background:#25242a;color:#f7f3ef;border-right:0}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1rem}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#f4efeb!important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#b9b4bf!important}
[data-testid="stSidebar"] [data-testid="stRadio"]{width:100%!important}
[data-testid="stSidebar"] [data-testid="stRadio"]>div{gap:8px;width:100%!important}
[data-testid="stSidebar"] [role="radiogroup"]>div{width:100%}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:10px 12px;border:1px solid transparent;box-sizing:border-box;width:100%;border-radius:8px;background:#ffffff06;cursor:pointer;transition:background .16s ease}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#ffffff10}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#b992682d;border:1px solid #b9926855}
[data-testid="stSidebar"] [data-testid="stLinkButton"] a,[data-testid="stSidebar"] [data-testid="stButton"] button{background:#ffffff0c;border-color:#ffffff20;color:#f4efeb;width:100%}
.naf-studio-brand{padding:4px 0 22px;border-bottom:1px solid #ffffff18;margin-bottom:20px}
.naf-studio-brand strong{display:block;font:500 32px/1.1 Georgia,serif;letter-spacing:-1px;color:#f5e8dc}
.naf-studio-brand span{display:block;margin-top:8px;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#b8a698}
.naf-workspace-kicker{font-size:11px;font-weight:600;letter-spacing:1.8px;text-transform:uppercase;color:#9a7c64;margin:0 0 8px}
.naf-workspace-header{margin:0 0 12px}
.naf-workspace-header h1{font-size:32px;letter-spacing:-1px;line-height:1.2;margin:0 0 8px;color:#29272d}
.naf-workspace-header p{font-size:14px;color:#77727c;margin:0;line-height:1.6}
.naf-status{display:inline-flex;align-items:center;gap:8px;padding:7px 12px;border-radius:99px;background:#eaf3ed;color:#3c7254;font-size:12px;font-weight:600}
.naf-status.pending{background:#fff0d8;color:#916b2c}
.naf-status:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
[data-testid="stMetric"]{padding:18px 20px;background:white;border:1px solid #e6e4e9;border-radius:12px;box-shadow:0 2px 4px #24212a03}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p{color:#85808b!important;font-size:12px}
[data-testid="stMetricValue"],[data-testid="stMetricValue"]>div{color:#29272d!important;font-size:32px;font-weight:600;letter-spacing:-1px}
[data-testid="stForm"],[data-testid="stVerticalBlockBorderWrapper"]>div{border-radius:12px!important}
[data-testid="stForm"]{background:white;border:1px solid #e6e4e9;padding:22px}
[data-testid="stDataFrame"]{border-radius:10px;overflow:hidden}
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stTextArea"] textarea{background:#fcfcfd;color:#29272d;caret-color:#765c49}
[data-testid="stTextInput"]>div,[data-testid="stNumberInput"]>div,[data-testid="stTextArea"]>div,[data-baseweb="select"]>div{background:#fcfcfd;color:#29272d;border-color:#ddd8e1}
[data-baseweb="select"] span,[data-baseweb="select"] input{color:#29272d!important}
[data-testid="stFileUploaderDropzone"]{background:#f7f6f8;border-color:#ddd8e1;color:#443d49}
[data-testid="stProgressBarTrack"]{background:#ede8e2}
[data-testid="stProgressBarTrack"]>div{background:#aa8a70}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{background:#765c49;border-color:#765c49;color:white;border-radius:8px}
[data-testid="stMain"] button[kind="primary"] p,[data-testid="stMain"] button[kind="primaryFormSubmit"] p{color:#fff}
[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,[data-testid="stLinkButton"] a{min-height:40px;border-radius:8px;font-weight:500}
h2{font-size:21px!important;letter-spacing:-.3px}h3{font-size:17px!important}
.naf-summary-row{display:flex;align-items:center;justify-content:space-between;padding:12px 0;border-bottom:1px solid #eeeaf0;font-size:13px}
.naf-summary-row:last-child{border:0}.naf-summary-row span{color:#7a737f}.naf-summary-row strong{color:#34303a;font-weight:600}
.naf-panel-heading{font-size:11px;font-weight:600;letter-spacing:1.3px;text-transform:uppercase;color:#99816f;margin:0 0 8px}
@media(max-width:700px){[data-testid="stMainBlockContainer"]{padding:4rem 1rem 3rem}.naf-workspace-header h1{font-size:27px}[data-testid="stForm"]{padding:16px}[data-testid="stMetric"]{padding:14px}[data-testid="stMetricValue"]{font-size:26px}}
</style>'''


def header(st, title, description, pending):
    st.markdown('<p class="naf-workspace-kicker">NAF BY NAFEES / COLLECTION STUDIO</p><div class="naf-workspace-header"><h1>'+html.escape(title)+'</h1><p>'+html.escape(description)+'</p></div>',unsafe_allow_html=True)
    st.markdown('<span class="naf-status'+(' pending' if pending else '')+'">'+('Unpublished changes' if pending else 'All changes published')+'</span>',unsafe_allow_html=True)


def summary(st, rows):
    st.markdown(''.join('<div class="naf-summary-row"><span>'+html.escape(str(label))+'</span><strong>'+html.escape(str(value))+'</strong></div>' for label,value in rows),unsafe_allow_html=True)
