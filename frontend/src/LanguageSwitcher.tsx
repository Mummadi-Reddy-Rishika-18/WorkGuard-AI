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

const originalText = new WeakMap<Text, string>()
const originalAttributes = new WeakMap<Element, Map<string, string>>()

function translatePage(language: Language) {
  if (typeof document === 'undefined') return
  document.documentElement.lang = language
  const dictionary: Record<string, string> = language === 'en' ? {} : dictionaries[language]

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
