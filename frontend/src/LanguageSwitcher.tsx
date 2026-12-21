import { useEffect, useState } from 'react'

type Language = 'en' | 'kn' | 'hi' | 'te' | 'ta' | 'ml'

const labels: Record<Language, string> = {
  en: 'English',
  kn: 'ಕನ್ನಡ',
  hi: 'हिन्दी',
  te: 'తెలుగు',
  ta: 'தமிழ்',
  ml: 'മലയാളം',
}

const dictionaries: Record<Exclude<Language, 'en'>, Record<string, string>> = {
  kn: {
    'Language': 'ಭಾಷೆ', 'Dashboard': 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್', 'HR Analytics': 'HR ವಿಶ್ಲೇಷಣೆ',
    'Employees': 'ಉದ್ಯೋಗಿಗಳು', 'Attendance': 'ಹಾಜರಾತಿ', 'Leave': 'ರಜೆ',
    'Payroll': 'ವೇತನ ಪಟ್ಟಿ', 'Compliance': 'ಅನುಸರಣೆ', 'Notification History': 'ಅಧಿಸೂಚನೆ ಇತಿಹಾಸ',
    'Reports': 'ವರದಿಗಳು', 'Record-Risk Detection': 'ದಾಖಲೆ ಅಪಾಯ ಪತ್ತೆ',
    'AI Workforce Assistant': 'AI ಕಾರ್ಯಪಡೆ ಸಹಾಯಕ', 'Workflow Builder': 'ವರ್ಕ್‌ಫ್ಲೋ ನಿರ್ಮಾಪಕ',
    'Team Management': 'ತಂಡ ನಿರ್ವಹಣೆ', 'Inventory': 'ದಾಸ್ತಾನು', 'Sales & Billing': 'ಮಾರಾಟ ಮತ್ತು ಬಿಲ್ಲಿಂಗ್',
    'Business Settings': 'ವ್ಯವಹಾರ ಸೆಟ್ಟಿಂಗ್‌ಗಳು', 'Employee Portal': 'ಉದ್ಯೋಗಿ ಪೋರ್ಟಲ್',
    'Manage your organization in one place': 'ನಿಮ್ಮ ಸಂಸ್ಥೆಯನ್ನು ಒಂದೇ ಸ್ಥಳದಲ್ಲಿ ನಿರ್ವಹಿಸಿ',
    'Workforce Workspace': 'ಕಾರ್ಯಪಡೆ ಕಾರ್ಯಸ್ಥಳ', 'Refresh data': 'ಡೇಟಾ ರಿಫ್ರೆಶ್ ಮಾಡಿ',
    'Notifications': 'ಅಧಿಸೂಚನೆಗಳು', 'Search': 'ಹುಡುಕಿ', 'Add Employee': 'ಉದ್ಯೋಗಿಯನ್ನು ಸೇರಿಸಿ',
    'Add': 'ಸೇರಿಸಿ', 'Edit': 'ತಿದ್ದುಪಡಿ', 'Delete': 'ಅಳಿಸಿ', 'Save': 'ಉಳಿಸಿ',
    'Save Changes': 'ಬದಲಾವಣೆಗಳನ್ನು ಉಳಿಸಿ', 'Cancel': 'ರದ್ದುಮಾಡಿ', 'Close': 'ಮುಚ್ಚಿ',
    'Submit': 'ಸಲ್ಲಿಸಿ', 'Loading...': 'ಲೋಡ್ ಆಗುತ್ತಿದೆ...', 'Saving...': 'ಉಳಿಸಲಾಗುತ್ತಿದೆ...',
    'Active': 'ಸಕ್ರಿಯ', 'Inactive': 'ನಿಷ್ಕ್ರಿಯ', 'Present': 'ಹಾಜರು', 'Absent': 'ಗೈರು',
    'Pending': 'ಬಾಕಿ', 'Paid': 'ಪಾವತಿಸಲಾಗಿದೆ', 'Valid': 'ಮಾನ್ಯ', 'Expired': 'ಅವಧಿ ಮುಗಿದಿದೆ',
    'Expiring Soon': 'ಶೀಘ್ರದಲ್ಲೇ ಅವಧಿ ಮುಗಿಯಲಿದೆ', 'All': 'ಎಲ್ಲವೂ',
    'Employee': 'ಉದ್ಯೋಗಿ', 'Department': 'ವಿಭಾಗ', 'Designation': 'ಹುದ್ದೆ',
    'Email': 'ಇಮೇಲ್', 'Phone': 'ಫೋನ್', 'Date': 'ದಿನಾಂಕ', 'Status': 'ಸ್ಥಿತಿ',
    'Remarks': 'ಟಿಪ್ಪಣಿಗಳು', 'Actions': 'ಕ್ರಿಯೆಗಳು', 'Total Employees': 'ಒಟ್ಟು ಉದ್ಯೋಗಿಗಳು',
    'Mark Attendance': 'ಹಾಜರಾತಿ ಗುರುತಿಸಿ', 'Create Payroll': 'ವೇತನ ಪಟ್ಟಿ ರಚಿಸಿ',
    'Upload Compliance Document': 'ಅನುಸರಣೆ ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
  },
  hi: {
    'Language': 'भाषा', 'Dashboard': 'डैशबोर्ड', 'HR Analytics': 'एचआर विश्लेषण',
    'Employees': 'कर्मचारी', 'Attendance': 'उपस्थिति', 'Leave': 'छुट्टी',
    'Payroll': 'वेतन', 'Compliance': 'अनुपालन', 'Notification History': 'सूचना इतिहास',
    'Reports': 'रिपोर्ट', 'Record-Risk Detection': 'रिकॉर्ड जोखिम पहचान',
    'AI Workforce Assistant': 'AI कार्यबल सहायक', 'Workflow Builder': 'वर्कफ़्लो बिल्डर',
    'Team Management': 'टीम प्रबंधन', 'Inventory': 'इन्वेंटरी', 'Sales & Billing': 'बिक्री और बिलिंग',
    'Business Settings': 'व्यवसाय सेटिंग्स', 'Employee Portal': 'कर्मचारी पोर्टल',
    'Manage your organization in one place': 'अपने संगठन को एक ही जगह प्रबंधित करें',
    'Workforce Workspace': 'कार्यबल कार्यक्षेत्र', 'Refresh data': 'डेटा रीफ़्रेश करें',
    'Notifications': 'सूचनाएँ', 'Search': 'खोजें', 'Add Employee': 'कर्मचारी जोड़ें',
    'Add': 'जोड़ें', 'Edit': 'संपादित करें', 'Delete': 'हटाएँ', 'Save': 'सहेजें',
    'Save Changes': 'बदलाव सहेजें', 'Cancel': 'रद्द करें', 'Close': 'बंद करें',
    'Submit': 'जमा करें', 'Loading...': 'लोड हो रहा है...', 'Saving...': 'सहेजा जा रहा है...',
    'Active': 'सक्रिय', 'Inactive': 'निष्क्रिय', 'Present': 'उपस्थित', 'Absent': 'अनुपस्थित',
    'Pending': 'लंबित', 'Paid': 'भुगतान किया गया', 'Valid': 'मान्य', 'Expired': 'समाप्त',
    'Expiring Soon': 'जल्द समाप्त होगा', 'All': 'सभी', 'Employee': 'कर्मचारी',
    'Department': 'विभाग', 'Designation': 'पद', 'Email': 'ईमेल', 'Phone': 'फ़ोन',
    'Date': 'तारीख', 'Status': 'स्थिति', 'Remarks': 'टिप्पणियाँ', 'Actions': 'कार्रवाइयाँ',
    'Total Employees': 'कुल कर्मचारी', 'Mark Attendance': 'उपस्थिति दर्ज करें',
    'Create Payroll': 'वेतन तैयार करें', 'Upload Compliance Document': 'अनुपालन दस्तावेज़ अपलोड करें',
  },
  te: {
    'Language': 'భాష', 'Dashboard': 'డ్యాష్‌బోర్డ్', 'HR Analytics': 'HR విశ్లేషణ',
    'Employees': 'ఉద్యోగులు', 'Attendance': 'హాజరు', 'Leave': 'సెలవు',
    'Payroll': 'జీతాల వివరాలు', 'Compliance': 'నిబంధనల అనుసరణ', 'Notification History': 'నోటిఫికేషన్ చరిత్ర',
    'Reports': 'నివేదికలు', 'Record-Risk Detection': 'రికార్డు ప్రమాద గుర్తింపు',
    'AI Workforce Assistant': 'AI వర్క్‌ఫోర్స్ సహాయకుడు', 'Workflow Builder': 'వర్క్‌ఫ్లో బిల్డర్',
    'Team Management': 'బృంద నిర్వహణ', 'Inventory': 'ఇన్వెంటరీ', 'Sales & Billing': 'అమ్మకాలు మరియు బిల్లింగ్',
    'Business Settings': 'వ్యాపార సెట్టింగ్‌లు', 'Employee Portal': 'ఉద్యోగి పోర్టల్',
    'Manage your organization in one place': 'మీ సంస్థను ఒకే చోట నిర్వహించండి',
    'Workforce Workspace': 'వర్క్‌ఫోర్స్ వర్క్‌స్పేస్', 'Refresh data': 'డేటాను రిఫ్రెష్ చేయండి',
    'Notifications': 'నోటిఫికేషన్‌లు', 'Search': 'వెతకండి', 'Add Employee': 'ఉద్యోగిని జోడించండి',
    'Add': 'జోడించండి', 'Edit': 'సవరించండి', 'Delete': 'తొలగించండి', 'Save': 'సేవ్ చేయండి',
    'Save Changes': 'మార్పులను సేవ్ చేయండి', 'Cancel': 'రద్దు చేయండి', 'Close': 'మూసివేయండి',
    'Submit': 'సమర్పించండి', 'Loading...': 'లోడ్ అవుతోంది...', 'Saving...': 'సేవ్ అవుతోంది...',
    'Active': 'క్రియాశీలం', 'Inactive': 'నిష్క్రియం', 'Present': 'హాజరు', 'Absent': 'గైర్హాజరు',
    'Pending': 'పెండింగ్', 'Paid': 'చెల్లించబడింది', 'Valid': 'చెల్లుబాటు అవుతుంది',
    'Expired': 'గడువు ముగిసింది', 'Expiring Soon': 'త్వరలో గడువు ముగుస్తుంది', 'All': 'అన్నీ',
    'Employee': 'ఉద్యోగి', 'Department': 'విభాగం', 'Designation': 'హోదా', 'Email': 'ఈమెయిల్',
    'Phone': 'ఫోన్', 'Date': 'తేదీ', 'Status': 'స్థితి', 'Remarks': 'వ్యాఖ్యలు',
    'Actions': 'చర్యలు', 'Total Employees': 'మొత్తం ఉద్యోగులు',
    'Mark Attendance': 'హాజరును నమోదు చేయండి', 'Create Payroll': 'జీతాల పట్టికను సృష్టించండి',
    'Upload Compliance Document': 'కంప్లయన్స్ పత్రాన్ని అప్‌లోడ్ చేయండి',
  },
  ta: {
    'Language': 'மொழி', 'Dashboard': 'டாஷ்போர்டு', 'HR Analytics': 'HR பகுப்பாய்வு',
    'Employees': 'பணியாளர்கள்', 'Attendance': 'வருகைப் பதிவு', 'Leave': 'விடுப்பு',
    'Payroll': 'ஊதியம்', 'Compliance': 'இணக்கப்பாடு', 'Notification History': 'அறிவிப்பு வரலாறு',
    'Reports': 'அறிக்கைகள்', 'Record-Risk Detection': 'பதிவு ஆபத்து கண்டறிதல்',
    'AI Workforce Assistant': 'AI பணியாளர் உதவியாளர்', 'Workflow Builder': 'பணிப்பாய்வு உருவாக்கி',
    'Team Management': 'குழு மேலாண்மை', 'Inventory': 'சரக்குப் பட்டியல்', 'Sales & Billing': 'விற்பனை மற்றும் பில்லிங்',
    'Business Settings': 'வணிக அமைப்புகள்', 'Employee Portal': 'பணியாளர் தளம்',
    'Manage your organization in one place': 'உங்கள் நிறுவனத்தை ஒரே இடத்தில் நிர்வகிக்கவும்',
    'Workforce Workspace': 'பணியாளர் பணியிடம்', 'Refresh data': 'தரவைப் புதுப்பிக்கவும்',
    'Notifications': 'அறிவிப்புகள்', 'Search': 'தேடல்', 'Add Employee': 'பணியாளரைச் சேர்க்கவும்',
    'Add': 'சேர்', 'Edit': 'திருத்து', 'Delete': 'நீக்கு', 'Save': 'சேமி',
    'Save Changes': 'மாற்றங்களைச் சேமி', 'Cancel': 'ரத்து செய்', 'Close': 'மூடு',
    'Submit': 'சமர்ப்பி', 'Loading...': 'ஏற்றப்படுகிறது...', 'Saving...': 'சேமிக்கப்படுகிறது...',
    'Active': 'செயலில்', 'Inactive': 'செயலற்றது', 'Present': 'வருகை', 'Absent': 'வரவில்லை',
    'Pending': 'நிலுவையில்', 'Paid': 'செலுத்தப்பட்டது', 'Valid': 'செல்லுபடியாகும்',
    'Expired': 'காலாவதியானது', 'Expiring Soon': 'விரைவில் காலாவதியாகும்', 'All': 'அனைத்தும்',
    'Employee': 'பணியாளர்', 'Department': 'துறை', 'Designation': 'பதவி', 'Email': 'மின்னஞ்சல்',
    'Phone': 'தொலைபேசி', 'Date': 'தேதி', 'Status': 'நிலை', 'Remarks': 'குறிப்புகள்',
    'Actions': 'செயல்கள்', 'Total Employees': 'மொத்த பணியாளர்கள்',
    'Mark Attendance': 'வருகையைப் பதிவு செய்', 'Create Payroll': 'ஊதியத்தை உருவாக்கு',
    'Upload Compliance Document': 'இணக்க ஆவணத்தைப் பதிவேற்று',
  },
  ml: {
    'Language': 'ഭാഷ', 'Dashboard': 'ഡാഷ്ബോർഡ്', 'HR Analytics': 'HR വിശകലനം',
    'Employees': 'ജീവനക്കാർ', 'Attendance': 'ഹാജർ', 'Leave': 'അവധി',
    'Payroll': 'ശമ്പളപ്പട്ടിക', 'Compliance': 'അനുസരണം', 'Notification History': 'അറിയിപ്പ് ചരിത്രം',
    'Reports': 'റിപ്പോർട്ടുകൾ', 'Record-Risk Detection': 'രേഖാ അപകടസാധ്യത കണ്ടെത്തൽ',
    'AI Workforce Assistant': 'AI ജീവനക്കാരുടെ സഹായി', 'Workflow Builder': 'വർക്ക്‌ഫ്ലോ ബിൽഡർ',
    'Team Management': 'ടീം മാനേജ്മെന്റ്', 'Inventory': 'ഇൻവെന്ററി', 'Sales & Billing': 'വിൽപ്പനയും ബില്ലിംഗും',
    'Business Settings': 'ബിസിനസ് ക്രമീകരണങ്ങൾ', 'Employee Portal': 'ജീവനക്കാരുടെ പോർട്ടൽ',
    'Manage your organization in one place': 'നിങ്ങളുടെ സ്ഥാപനത്തെ ഒരിടത്ത് നിയന്ത്രിക്കുക',
    'Workforce Workspace': 'വർക്ക്‌ഫോഴ്‌സ് വർക്ക്‌സ്‌പേസ്', 'Refresh data': 'ഡാറ്റ പുതുക്കുക',
    'Notifications': 'അറിയിപ്പുകൾ', 'Search': 'തിരയുക', 'Add Employee': 'ജീവനക്കാരനെ ചേർക്കുക',
    'Add': 'ചേർക്കുക', 'Edit': 'തിരുത്തുക', 'Delete': 'നീക്കം ചെയ്യുക', 'Save': 'സേവ് ചെയ്യുക',
    'Save Changes': 'മാറ്റങ്ങൾ സേവ് ചെയ്യുക', 'Cancel': 'റദ്ദാക്കുക', 'Close': 'അടയ്ക്കുക',
    'Submit': 'സമർപ്പിക്കുക', 'Loading...': 'ലോഡ് ചെയ്യുന്നു...', 'Saving...': 'സേവ് ചെയ്യുന്നു...',
    'Active': 'സജീവം', 'Inactive': 'നിഷ്ക്രിയം', 'Present': 'ഹാജർ', 'Absent': 'ഹാജരല്ല',
    'Pending': 'തീർപ്പാക്കാത്തത്', 'Paid': 'പണം നൽകി', 'Valid': 'സാധുവാണ്',
    'Expired': 'കാലാവധി കഴിഞ്ഞു', 'Expiring Soon': 'ഉടൻ കാലാവധി കഴിയും', 'All': 'എല്ലാം',
    'Employee': 'ജീവനക്കാരൻ', 'Department': 'വകുപ്പ്', 'Designation': 'പദവി', 'Email': 'ഇമെയിൽ',
    'Phone': 'ഫോൺ', 'Date': 'തീയതി', 'Status': 'നില', 'Remarks': 'കുറിപ്പുകൾ',
    'Actions': 'പ്രവർത്തനങ്ങൾ', 'Total Employees': 'ആകെ ജീവനക്കാർ',
    'Mark Attendance': 'ഹാജർ രേഖപ്പെടുത്തുക', 'Create Payroll': 'ശമ്പളപ്പട്ടിക സൃഷ്ടിക്കുക',
    'Upload Compliance Document': 'അനുസരണ രേഖ അപ്‌ലോഡ് ചെയ്യുക',
  },
}


const extendedDictionaries: Record<Exclude<Language, 'en'>, Record<string, string>> = {
  "kn": {
    "Workforce Management": "ಕಾರ್ಯಪಡೆ ನಿರ್ವಹಣೆ",
    "Verifying your account and loading your workspace…": "ನಿಮ್ಮ ಖಾತೆಯನ್ನು ಪರಿಶೀಲಿಸಿ ಕಾರ್ಯಸ್ಥಳವನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ…",
    "Try again": "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
    "You're all caught up": "ಎಲ್ಲಾ ಅಧಿಸೂಚನೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗಿದೆ",
    "No attendance, leave, payroll or compliance alerts right now.": "ಈಗ ಹಾಜರಾತಿ, ರಜೆ, ವೇತನ ಅಥವಾ ಅನುಸರಣೆ ಎಚ್ಚರಿಕೆಗಳಿಲ್ಲ.",
    "Your personal WorkGuard workspace.": "ನಿಮ್ಮ ವೈಯಕ್ತಿಕ WorkGuard ಕಾರ್ಯಸ್ಥಳ.",
    "Employee ID": "ಉದ್ಯೋಗಿ ಐಡಿ",
    "Joining Date": "ಸೇರ್ಪಡೆ ದಿನಾಂಕ",
    "Employment Status": "ಉದ್ಯೋಗ ಸ್ಥಿತಿ",
    "My Leave Requests": "ನನ್ನ ರಜೆ ವಿನಂತಿಗಳು",
    "Apply for Leave": "ರಜೆಗಾಗಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ",
    "No leave requests yet.": "ಇನ್ನೂ ಯಾವುದೇ ರಜೆ ವಿನಂತಿಗಳಿಲ್ಲ.",
    "My Attendance": "ನನ್ನ ಹಾಜರಾತಿ",
    "Check In": "ಒಳಬರುವ ಸಮಯ",
    "Check Out": "ಹೊರಹೋಗುವ ಸಮಯ",
    "No attendance records yet.": "ಇನ್ನೂ ಹಾಜರಾತಿ ದಾಖಲೆಗಳಿಲ್ಲ.",
    "My Payslips": "ನನ್ನ ವೇತನ ಚೀಟಿಗಳು",
    "Net Salary": "ನಿವ್ವಳ ವೇತನ",
    "Download": "ಡೌನ್‌ಲೋಡ್",
    "No payslips available yet.": "ಇನ್ನೂ ವೇತನ ಚೀಟಿಗಳಿಲ್ಲ.",
    "My Compliance Documents": "ನನ್ನ ಅನುಸರಣೆ ದಾಖಲೆಗಳು",
    "No documents available.": "ಯಾವುದೇ ದಾಖಲೆಗಳಿಲ್ಲ.",
    "Compliance Overview": "ಅನುಸರಣೆ ಅವಲೋಕನ",
    "Valid Documents": "ಮಾನ್ಯ ದಾಖಲೆಗಳು",
    "Expired Documents": "ಅವಧಿ ಮುಗಿದ ದಾಖಲೆಗಳು",
    "Recent Attendance": "ಇತ್ತೀಚಿನ ಹಾಜರಾತಿ",
    "Recent Employees": "ಇತ್ತೀಚಿನ ಉದ್ಯೋಗಿಗಳು",
    "Monthly HR Analytics": "ಮಾಸಿಕ HR ವಿಶ್ಲೇಷಣೆ",
    "Attendance Trends": "ಹಾಜರಾತಿ ಪ್ರವೃತ್ತಿಗಳು",
    "Monthly Payroll Expenditure": "ಮಾಸಿಕ ವೇತನ ವೆಚ್ಚ",
    "Employee Management": "ಉದ್ಯೋಗಿ ನಿರ್ವಹಣೆ",
    "All Departments": "ಎಲ್ಲಾ ವಿಭಾಗಗಳು",
    "All Statuses": "ಎಲ್ಲಾ ಸ್ಥಿತಿಗಳು",
    "On Leave": "ರಜೆಯಲ್ಲಿದ್ದಾರೆ",
    "Salary": "ವೇತನ",
    "Attendance Management": "ಹಾಜರಾತಿ ನಿರ್ವಹಣೆ",
    "View only": "ವೀಕ್ಷಣೆ ಮಾತ್ರ",
    "Leave Management": "ರಜೆ ನಿರ್ವಹಣೆ",
    "Leave Requests": "ರಜೆ ವಿನಂತಿಗಳು",
    "Leave Type": "ರಜೆ ಪ್ರಕಾರ",
    "Start Date": "ಆರಂಭ ದಿನಾಂಕ",
    "End Date": "ಅಂತಿಮ ದಿನಾಂಕ",
    "Reason": "ಕಾರಣ",
    "Payroll Management": "ವೇತನ ನಿರ್ವಹಣೆ",
    "Payroll Records": "ವೇತನ ದಾಖಲೆಗಳು",
    "Basic Salary": "ಮೂಲ ವೇತನ",
    "Allowances": "ಭತ್ಯೆಗಳು",
    "Deductions": "ಕಡಿತಗಳು",
    "Compliance Documents": "ಅನುಸರಣೆ ದಾಖಲೆಗಳು",
    "Issue Date": "ನೀಡಿದ ದಿನಾಂಕ",
    "Expiry Date": "ಅವಧಿ ಮುಕ್ತಾಯ ದಿನಾಂಕ",
    "No file": "ಫೈಲ್ ಇಲ್ಲ",
    "Notification History": "ಅಧಿಸೂಚನೆ ಇತಿಹಾಸ",
    "Total notifications": "ಒಟ್ಟು ಅಧಿಸೂಚನೆಗಳು",
    "Unread": "ಓದದವು",
    "Read": "ಓದಿದವು",
    "Category": "ವರ್ಗ",
    "No notification history yet": "ಇನ್ನೂ ಅಧಿಸೂಚನೆ ಇತಿಹಾಸವಿಲ್ಲ",
    "No matching notifications": "ಹೊಂದಾಣಿಕೆಯ ಅಧಿಸೂಚನೆಗಳಿಲ್ಲ",
    "AI Workforce Assistant": "AI ಕಾರ್ಯಪಡೆ ಸಹಾಯಕ",
    "Ask questions about your organization's workforce records.": "ನಿಮ್ಮ ಸಂಸ್ಥೆಯ ಕಾರ್ಯಪಡೆ ದಾಖಲೆಗಳ ಬಗ್ಗೆ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ.",
    "How can I help you today?": "ಇಂದು ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?",
    "Your question": "ನಿಮ್ಮ ಪ್ರಶ್ನೆ",
    "Record-Risk Detection": "ದಾಖಲೆ ಅಪಾಯ ಪತ್ತೆ",
    "Detected Findings": "ಪತ್ತೆಯಾದ ಅಂಶಗಳು",
    "No risks detected": "ಯಾವುದೇ ಅಪಾಯಗಳು ಪತ್ತೆಯಾಗಿಲ್ಲ",
    "Full Name": "ಪೂರ್ಣ ಹೆಸರು",
    "Monthly Salary (₹)": "ಮಾಸಿಕ ವೇತನ (₹)",
    "Select active employee": "ಸಕ್ರಿಯ ಉದ್ಯೋಗಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
    "Half Day": "ಅರ್ಧ ದಿನ",
    "Document Type": "ದಾಖಲೆ ಪ್ರಕಾರ",
    "Document Name": "ದಾಖಲೆಯ ಹೆಸರು",
    "Document File": "ದಾಖಲೆ ಫೈಲ್",
    "Notes": "ಟಿಪ್ಪಣಿಗಳು"
  },
  "hi": {
    "Workforce Management": "कार्यबल प्रबंधन",
    "Verifying your account and loading your workspace…": "आपका खाता सत्यापित किया जा रहा है और कार्यक्षेत्र लोड हो रहा है…",
    "Try again": "फिर से प्रयास करें",
    "You're all caught up": "आपने सभी सूचनाएँ देख ली हैं",
    "No attendance, leave, payroll or compliance alerts right now.": "अभी उपस्थिति, छुट्टी, वेतन या अनुपालन संबंधी कोई चेतावनी नहीं है।",
    "Your personal WorkGuard workspace.": "आपका व्यक्तिगत WorkGuard कार्यक्षेत्र।",
    "Employee ID": "कर्मचारी आईडी",
    "Joining Date": "कार्यग्रहण तिथि",
    "Employment Status": "रोज़गार स्थिति",
    "My Leave Requests": "मेरे छुट्टी अनुरोध",
    "Apply for Leave": "छुट्टी के लिए आवेदन करें",
    "No leave requests yet.": "अभी तक छुट्टी का कोई अनुरोध नहीं है।",
    "My Attendance": "मेरी उपस्थिति",
    "Check In": "आने का समय",
    "Check Out": "जाने का समय",
    "No attendance records yet.": "अभी तक उपस्थिति रिकॉर्ड नहीं हैं।",
    "My Payslips": "मेरी वेतन पर्चियाँ",
    "Net Salary": "शुद्ध वेतन",
    "Download": "डाउनलोड",
    "No payslips available yet.": "अभी वेतन पर्चियाँ उपलब्ध नहीं हैं।",
    "My Compliance Documents": "मेरे अनुपालन दस्तावेज़",
    "No documents available.": "कोई दस्तावेज़ उपलब्ध नहीं है।",
    "Compliance Overview": "अनुपालन अवलोकन",
    "Valid Documents": "वैध दस्तावेज़",
    "Expired Documents": "समाप्त दस्तावेज़",
    "Recent Attendance": "हाल की उपस्थिति",
    "Recent Employees": "हाल के कर्मचारी",
    "Monthly HR Analytics": "मासिक HR विश्लेषण",
    "Attendance Trends": "उपस्थिति रुझान",
    "Monthly Payroll Expenditure": "मासिक वेतन व्यय",
    "Employee Management": "कर्मचारी प्रबंधन",
    "All Departments": "सभी विभाग",
    "All Statuses": "सभी स्थितियाँ",
    "On Leave": "छुट्टी पर",
    "Salary": "वेतन",
    "Attendance Management": "उपस्थिति प्रबंधन",
    "View only": "केवल देखें",
    "Leave Management": "छुट्टी प्रबंधन",
    "Leave Requests": "छुट्टी अनुरोध",
    "Leave Type": "छुट्टी का प्रकार",
    "Start Date": "प्रारंभ तिथि",
    "End Date": "समाप्ति तिथि",
    "Reason": "कारण",
    "Payroll Management": "वेतन प्रबंधन",
    "Payroll Records": "वेतन रिकॉर्ड",
    "Basic Salary": "मूल वेतन",
    "Allowances": "भत्ते",
    "Deductions": "कटौतियाँ",
    "Compliance Documents": "अनुपालन दस्तावेज़",
    "Issue Date": "जारी करने की तिथि",
    "Expiry Date": "समाप्ति तिथि",
    "No file": "कोई फ़ाइल नहीं",
    "Total notifications": "कुल सूचनाएँ",
    "Unread": "अपठित",
    "Read": "पढ़ी गई",
    "Category": "श्रेणी",
    "No notification history yet": "अभी सूचना इतिहास उपलब्ध नहीं है",
    "No matching notifications": "कोई मेल खाती सूचना नहीं",
    "AI Workforce Assistant": "AI कार्यबल सहायक",
    "Ask questions about your organization's workforce records.": "अपने संगठन के कार्यबल रिकॉर्ड के बारे में प्रश्न पूछें।",
    "How can I help you today?": "आज मैं आपकी कैसे मदद कर सकता हूँ?",
    "Your question": "आपका प्रश्न",
    "Detected Findings": "पता लगाए गए निष्कर्ष",
    "No risks detected": "कोई जोखिम नहीं मिला",
    "Full Name": "पूरा नाम",
    "Monthly Salary (₹)": "मासिक वेतन (₹)",
    "Select active employee": "सक्रिय कर्मचारी चुनें",
    "Half Day": "आधा दिन",
    "Document Type": "दस्तावेज़ का प्रकार",
    "Document Name": "दस्तावेज़ का नाम",
    "Document File": "दस्तावेज़ फ़ाइल",
    "Notes": "टिप्पणियाँ"
  },
  "te": {
    "Workforce Management": "వర్క్‌ఫోర్స్ నిర్వహణ",
    "Verifying your account and loading your workspace…": "మీ ఖాతాను ధృవీకరించి వర్క్‌స్పేస్‌ను లోడ్ చేస్తున్నాము…",
    "Try again": "మళ్లీ ప్రయత్నించండి",
    "You're all caught up": "అన్ని నోటిఫికేషన్‌లను చూశారు",
    "No attendance, leave, payroll or compliance alerts right now.": "ప్రస్తుతం హాజరు, సెలవు, పేరోల్ లేదా కంప్లయన్స్ హెచ్చరికలు లేవు.",
    "Your personal WorkGuard workspace.": "మీ వ్యక్తిగత WorkGuard వర్క్‌స్పేస్.",
    "Employee ID": "ఉద్యోగి ఐడి",
    "Joining Date": "చేరిన తేదీ",
    "Employment Status": "ఉద్యోగ స్థితి",
    "My Leave Requests": "నా సెలవు అభ్యర్థనలు",
    "Apply for Leave": "సెలవు కోసం దరఖాస్తు చేయండి",
    "No leave requests yet.": "ఇంకా సెలవు అభ్యర్థనలు లేవు.",
    "My Attendance": "నా హాజరు",
    "Check In": "లోపలికి వచ్చిన సమయం",
    "Check Out": "బయటకు వెళ్లిన సమయం",
    "No attendance records yet.": "ఇంకా హాజరు రికార్డులు లేవు.",
    "My Payslips": "నా పే స్లిప్‌లు",
    "Net Salary": "నికర జీతం",
    "Download": "డౌన్‌లోడ్",
    "No payslips available yet.": "ఇంకా పే స్లిప్‌లు అందుబాటులో లేవు.",
    "My Compliance Documents": "నా కంప్లయన్స్ పత్రాలు",
    "No documents available.": "పత్రాలు అందుబాటులో లేవు.",
    "Compliance Overview": "కంప్లయన్స్ అవలోకనం",
    "Valid Documents": "చెల్లుబాటు అయ్యే పత్రాలు",
    "Expired Documents": "గడువు ముగిసిన పత్రాలు",
    "Recent Attendance": "ఇటీవలి హాజరు",
    "Recent Employees": "ఇటీవలి ఉద్యోగులు",
    "Monthly HR Analytics": "నెలవారీ HR విశ్లేషణ",
    "Attendance Trends": "హాజరు ధోరణులు",
    "Monthly Payroll Expenditure": "నెలవారీ పేరోల్ ఖర్చు",
    "Employee Management": "ఉద్యోగుల నిర్వహణ",
    "All Departments": "అన్ని విభాగాలు",
    "All Statuses": "అన్ని స్థితులు",
    "On Leave": "సెలవులో",
    "Salary": "జీతం",
    "Attendance Management": "హాజరు నిర్వహణ",
    "View only": "వీక్షణ మాత్రమే",
    "Leave Management": "సెలవుల నిర్వహణ",
    "Leave Requests": "సెలవు అభ్యర్థనలు",
    "Leave Type": "సెలవు రకం",
    "Start Date": "ప్రారంభ తేదీ",
    "End Date": "ముగింపు తేదీ",
    "Reason": "కారణం",
    "Payroll Management": "పేరోల్ నిర్వహణ",
    "Payroll Records": "పేరోల్ రికార్డులు",
    "Basic Salary": "ప్రాథమిక జీతం",
    "Allowances": "అలవెన్సులు",
    "Deductions": "తగ్గింపులు",
    "Compliance Documents": "కంప్లయన్స్ పత్రాలు",
    "Issue Date": "జారీ తేదీ",
    "Expiry Date": "గడువు తేదీ",
    "No file": "ఫైల్ లేదు",
    "Total notifications": "మొత్తం నోటిఫికేషన్‌లు",
    "Unread": "చదవనివి",
    "Read": "చదివినవి",
    "Category": "వర్గం",
    "No notification history yet": "ఇంకా నోటిఫికేషన్ చరిత్ర లేదు",
    "No matching notifications": "సరిపోలే నోటిఫికేషన్‌లు లేవు",
    "AI Workforce Assistant": "AI వర్క్‌ఫోర్స్ సహాయకుడు",
    "Ask questions about your organization's workforce records.": "మీ సంస్థ ఉద్యోగుల రికార్డుల గురించి ప్రశ్నలు అడగండి.",
    "How can I help you today?": "ఈ రోజు నేను మీకు ఎలా సహాయపడగలను?",
    "Your question": "మీ ప్రశ్న",
    "Detected Findings": "గుర్తించిన అంశాలు",
    "No risks detected": "ఎలాంటి ప్రమాదాలు గుర్తించబడలేదు",
    "Full Name": "పూర్తి పేరు",
    "Monthly Salary (₹)": "నెలవారీ జీతం (₹)",
    "Select active employee": "క్రియాశీల ఉద్యోగిని ఎంచుకోండి",
    "Half Day": "సగం రోజు",
    "Document Type": "పత్రం రకం",
    "Document Name": "పత్రం పేరు",
    "Document File": "పత్రం ఫైల్",
    "Notes": "గమనికలు"
  },
  "ta": {
    "Workforce Management": "பணியாளர் மேலாண்மை",
    "Verifying your account and loading your workspace…": "உங்கள் கணக்கைச் சரிபார்த்து பணியிடத்தை ஏற்றுகிறது…",
    "Try again": "மீண்டும் முயற்சிக்கவும்",
    "You're all caught up": "அனைத்து அறிவிப்புகளையும் பார்த்துவிட்டீர்கள்",
    "No attendance, leave, payroll or compliance alerts right now.": "தற்போது வருகை, விடுப்பு, ஊதியம் அல்லது இணக்க எச்சரிக்கைகள் இல்லை.",
    "Your personal WorkGuard workspace.": "உங்கள் தனிப்பட்ட WorkGuard பணியிடம்.",
    "Employee ID": "பணியாளர் ஐடி",
    "Joining Date": "சேர்ந்த தேதி",
    "Employment Status": "வேலை நிலை",
    "My Leave Requests": "எனது விடுப்பு கோரிக்கைகள்",
    "Apply for Leave": "விடுப்புக்கு விண்ணப்பிக்கவும்",
    "No leave requests yet.": "இதுவரை விடுப்பு கோரிக்கைகள் இல்லை.",
    "My Attendance": "எனது வருகைப் பதிவு",
    "Check In": "உள்ளே வந்த நேரம்",
    "Check Out": "வெளியேறிய நேரம்",
    "No attendance records yet.": "இதுவரை வருகைப் பதிவுகள் இல்லை.",
    "My Payslips": "எனது ஊதியச் சீட்டுகள்",
    "Net Salary": "நிகர ஊதியம்",
    "Download": "பதிவிறக்கு",
    "No payslips available yet.": "இதுவரை ஊதியச் சீட்டுகள் இல்லை.",
    "My Compliance Documents": "எனது இணக்க ஆவணங்கள்",
    "No documents available.": "ஆவணங்கள் எதுவும் இல்லை.",
    "Compliance Overview": "இணக்க நிலை",
    "Valid Documents": "செல்லுபடியாகும் ஆவணங்கள்",
    "Expired Documents": "காலாவதியான ஆவணங்கள்",
    "Recent Attendance": "சமீபத்திய வருகை",
    "Recent Employees": "சமீபத்திய பணியாளர்கள்",
    "Monthly HR Analytics": "மாதாந்திர HR பகுப்பாய்வு",
    "Attendance Trends": "வருகைப் போக்குகள்",
    "Monthly Payroll Expenditure": "மாதாந்திர ஊதியச் செலவு",
    "Employee Management": "பணியாளர் மேலாண்மை",
    "All Departments": "அனைத்து துறைகளும்",
    "All Statuses": "அனைத்து நிலைகளும்",
    "On Leave": "விடுப்பில்",
    "Salary": "ஊதியம்",
    "Attendance Management": "வருகை மேலாண்மை",
    "View only": "பார்வைக்கு மட்டும்",
    "Leave Management": "விடுப்பு மேலாண்மை",
    "Leave Requests": "விடுப்பு கோரிக்கைகள்",
    "Leave Type": "விடுப்பு வகை",
    "Start Date": "தொடக்க தேதி",
    "End Date": "முடிவு தேதி",
    "Reason": "காரணம்",
    "Payroll Management": "ஊதிய மேலாண்மை",
    "Payroll Records": "ஊதியப் பதிவுகள்",
    "Basic Salary": "அடிப்படை ஊதியம்",
    "Allowances": "படிகள்",
    "Deductions": "கழிவுகள்",
    "Compliance Documents": "இணக்க ஆவணங்கள்",
    "Issue Date": "வழங்கிய தேதி",
    "Expiry Date": "காலாவதி தேதி",
    "No file": "கோப்பு இல்லை",
    "Total notifications": "மொத்த அறிவிப்புகள்",
    "Unread": "படிக்காதவை",
    "Read": "படித்தவை",
    "Category": "வகை",
    "No notification history yet": "இதுவரை அறிவிப்பு வரலாறு இல்லை",
    "No matching notifications": "பொருந்தும் அறிவிப்புகள் இல்லை",
    "AI Workforce Assistant": "AI பணியாளர் உதவியாளர்",
    "Ask questions about your organization's workforce records.": "உங்கள் நிறுவனப் பணியாளர் பதிவுகள் குறித்து கேள்விகள் கேளுங்கள்.",
    "How can I help you today?": "இன்று நான் உங்களுக்கு எப்படி உதவலாம்?",
    "Your question": "உங்கள் கேள்வி",
    "Detected Findings": "கண்டறியப்பட்டவை",
    "No risks detected": "ஆபத்துகள் எதுவும் கண்டறியப்படவில்லை",
    "Full Name": "முழுப் பெயர்",
    "Monthly Salary (₹)": "மாத ஊதியம் (₹)",
    "Select active employee": "செயலில் உள்ள பணியாளரைத் தேர்ந்தெடுக்கவும்",
    "Half Day": "அரை நாள்",
    "Document Type": "ஆவண வகை",
    "Document Name": "ஆவணப் பெயர்",
    "Document File": "ஆவணக் கோப்பு",
    "Notes": "குறிப்புகள்"
  },
  "ml": {
    "Workforce Management": "ജീവനക്കാരുടെ മാനേജ്മെന്റ്",
    "Verifying your account and loading your workspace…": "നിങ്ങളുടെ അക്കൗണ്ട് പരിശോധിച്ച് വർക്ക്‌സ്‌പേസ് ലോഡ് ചെയ്യുന്നു…",
    "Try again": "വീണ്ടും ശ്രമിക്കുക",
    "You're all caught up": "എല്ലാ അറിയിപ്പുകളും പരിശോധിച്ചു",
    "No attendance, leave, payroll or compliance alerts right now.": "ഇപ്പോൾ ഹാജർ, അവധി, പേറോൾ അല്ലെങ്കിൽ അനുസരണ മുന്നറിയിപ്പുകളില്ല.",
    "Your personal WorkGuard workspace.": "നിങ്ങളുടെ വ്യക്തിഗത WorkGuard വർക്ക്‌സ്‌പേസ്.",
    "Employee ID": "ജീവനക്കാരന്റെ ഐഡി",
    "Joining Date": "ചേർന്ന തീയതി",
    "Employment Status": "തൊഴിൽ നില",
    "My Leave Requests": "എന്റെ അവധി അഭ്യർത്ഥനകൾ",
    "Apply for Leave": "അവധിക്ക് അപേക്ഷിക്കുക",
    "No leave requests yet.": "ഇതുവരെ അവധി അഭ്യർത്ഥനകളില്ല.",
    "My Attendance": "എന്റെ ഹാജർ",
    "Check In": "പ്രവേശിച്ച സമയം",
    "Check Out": "പുറത്തുപോയ സമയം",
    "No attendance records yet.": "ഇതുവരെ ഹാജർ രേഖകളില്ല.",
    "My Payslips": "എന്റെ ശമ്പള സ്ലിപ്പുകൾ",
    "Net Salary": "ആകെ ശമ്പളം",
    "Download": "ഡൗൺലോഡ്",
    "No payslips available yet.": "ഇതുവരെ ശമ്പള സ്ലിപ്പുകളില്ല.",
    "My Compliance Documents": "എന്റെ അനുസരണ രേഖകൾ",
    "No documents available.": "രേഖകളൊന്നും ലഭ്യമല്ല.",
    "Compliance Overview": "അനുസരണ അവലോകനം",
    "Valid Documents": "സാധുവായ രേഖകൾ",
    "Expired Documents": "കാലാവധി കഴിഞ്ഞ രേഖകൾ",
    "Recent Attendance": "സമീപകാല ഹാജർ",
    "Recent Employees": "സമീപകാല ജീവനക്കാർ",
    "Monthly HR Analytics": "പ്രതിമാസ HR വിശകലനം",
    "Attendance Trends": "ഹാജർ പ്രവണതകൾ",
    "Monthly Payroll Expenditure": "പ്രതിമാസ ശമ്പള ചെലവ്",
    "Employee Management": "ജീവനക്കാരുടെ മാനേജ്മെന്റ്",
    "All Departments": "എല്ലാ വകുപ്പുകളും",
    "All Statuses": "എല്ലാ നിലകളും",
    "On Leave": "അവധിയിൽ",
    "Salary": "ശമ്പളം",
    "Attendance Management": "ഹാജർ മാനേജ്മെന്റ്",
    "View only": "കാണുക മാത്രം",
    "Leave Management": "അവധി മാനേജ്മെന്റ്",
    "Leave Requests": "അവധി അഭ്യർത്ഥനകൾ",
    "Leave Type": "അവധി തരം",
    "Start Date": "ആരംഭ തീയതി",
    "End Date": "അവസാന തീയതി",
    "Reason": "കാരണം",
    "Payroll Management": "ശമ്പള മാനേജ്മെന്റ്",
    "Payroll Records": "ശമ്പള രേഖകൾ",
    "Basic Salary": "അടിസ്ഥാന ശമ്പളം",
    "Allowances": "അലവൻസുകൾ",
    "Deductions": "കിഴിവുകൾ",
    "Compliance Documents": "അനുസരണ രേഖകൾ",
    "Issue Date": "നൽകിയ തീയതി",
    "Expiry Date": "കാലാവധി തീയതി",
    "No file": "ഫയലില്ല",
    "Total notifications": "ആകെ അറിയിപ്പുകൾ",
    "Unread": "വായിക്കാത്തവ",
    "Read": "വായിച്ചവ",
    "Category": "വിഭാഗം",
    "No notification history yet": "അറിയിപ്പ് ചരിത്രമില്ല",
    "No matching notifications": "പൊരുത്തപ്പെടുന്ന അറിയിപ്പുകളില്ല",
    "AI Workforce Assistant": "AI ജീവനക്കാരുടെ സഹായി",
    "Ask questions about your organization's workforce records.": "നിങ്ങളുടെ സ്ഥാപനത്തിലെ ജീവനക്കാരുടെ രേഖകളെക്കുറിച്ച് ചോദ്യങ്ങൾ ചോദിക്കുക.",
    "How can I help you today?": "ഇന്ന് എനിക്ക് നിങ്ങളെ എങ്ങനെ സഹായിക്കാനാകും?",
    "Your question": "നിങ്ങളുടെ ചോദ്യം",
    "Detected Findings": "കണ്ടെത്തിയ കാര്യങ്ങൾ",
    "No risks detected": "അപകടസാധ്യതകളൊന്നും കണ്ടെത്തിയില്ല",
    "Full Name": "പൂർണ്ണ പേര്",
    "Monthly Salary (₹)": "പ്രതിമാസ ശമ്പളം (₹)",
    "Select active employee": "സജീവ ജീവനക്കാരനെ തിരഞ്ഞെടുക്കുക",
    "Half Day": "അര ദിവസം",
    "Document Type": "രേഖയുടെ തരം",
    "Document Name": "രേഖയുടെ പേര്",
    "Document File": "രേഖാ ഫയൽ",
    "Notes": "കുറിപ്പുകൾ"
  }
}

const originalText = new WeakMap<Text, string>()
const originalAttributes = new WeakMap<Element, Map<string, string>>()

function translatePage(language: Language) {
  if (typeof document === 'undefined') return
  document.documentElement.lang = language
  const dictionary: Record<string, string> = language === 'en' ? {} : { ...dictionaries[language], ...extendedDictionaries[language] }

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let node: Node | null
  while ((node = walker.nextNode())) {
    const textNode = node as Text
    if (!originalText.has(textNode)) originalText.set(textNode, textNode.nodeValue || '')
    const original = originalText.get(textNode) || ''
    const trimmed = original.trim()
    if (!trimmed) continue
    const translated = dictionary[trimmed]
    if (translated) {
      const leading = original.match(/^\s*/)?.[0] || ''
      const trailing = original.match(/\s*$/)?.[0] || ''
      const nextValue = leading + translated + trailing
      if (textNode.nodeValue !== nextValue) textNode.nodeValue = nextValue
    } else if (textNode.nodeValue !== original) {
      textNode.nodeValue = original
    }
  }

  document.querySelectorAll<HTMLElement>('[title], [placeholder], [aria-label]').forEach(element => {
    const attrs = ['title', 'placeholder', 'aria-label']
    let saved = originalAttributes.get(element)
    if (!saved) {
      saved = new Map<string, string>()
      originalAttributes.set(element, saved)
    }
    attrs.forEach(attribute => {
      const current = element.getAttribute(attribute)
      if (current !== null && !saved!.has(attribute)) saved!.set(attribute, current)
      const original = saved!.get(attribute)
      if (original === undefined) return
      const translated = dictionary[original]
      const nextValue = language === 'en' ? original : translated || original
      if (current !== nextValue) element.setAttribute(attribute, nextValue)
    })
  })
}

export default function LanguageSwitcher() {
  const [language, setLanguage] = useState<Language>(() => {
    try {
      const saved = localStorage.getItem('workguard_language') as Language | null
      return saved && saved in labels ? saved : 'en'
    } catch {
      return 'en'
    }
  })

  useEffect(() => {
    translatePage(language)
    const observer = new MutationObserver(() => translatePage(language))
    if (document.body) observer.observe(document.body, {
      childList: true,
      characterData: true,
      subtree: true,
    })
    return () => observer.disconnect()
  }, [language])

  function changeLanguage(value: Language) {
    setLanguage(value)
    try {
      localStorage.setItem('workguard_language', value)
    } catch {
      // Language selection still works for the current session.
    }
  }

  return (
    <label className="inline-flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-2.5 py-2 text-sm text-gray-700 shadow-sm">
      <span aria-hidden="true">🌐</span>
      <span className="sr-only">Language</span>
      <select
        aria-label="Language"
        title="Language"
        value={language}
        onChange={event => changeLanguage(event.target.value as Language)}
        className="max-w-[118px] cursor-pointer bg-transparent text-sm font-medium outline-none"
      >
        {(Object.keys(labels) as Language[]).map(code => (
          <option key={code} value={code}>{labels[code]}</option>
        ))}
      </select>
    </label>
  )
}
