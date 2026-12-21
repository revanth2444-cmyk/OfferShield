import { DemoAnalysisReport } from '../types/offershield';

/**
 * Clearly-labeled fictional demonstration datasets for evaluating the OfferShield UI.
 * None of these entities represent real companies, recruiters, or live verification lookups.
 */
export const SAMPLE_REPORTS: DemoAnalysisReport[] = [
  {
    id: 'demo-advance-fee-01',
    isDemoData: true,
    demoScenarioLabel: 'Sample Scenario · Advance-Fee & Impersonation Pattern',
    opportunityTitle: 'Remote Data Analyst Intern (Paid)',
    companyName: 'Northbridge Analytics [Demo Entity]',
    recruiterName: 'R. Mehta (Unverified Contact)',
    recruitmentUrl: 'https://careers-northbridge-fasttrack.example',
    submittedDate: '2026-12-18',
    analysisType: 'Offer Letter & Message',
    riskLevel: 'high',
    illustrativeScore: 84,
    confidenceNote:
      'Illustrative demonstration score only · Not a probability of fraud or a validated statistical prediction',
    executiveSummary:
      'This synthetic demonstration submission combines high-concern scenario assumptions commonly associated with advance-fee internship scams: an upfront security deposit request prior to onboarding, an external messaging channel replacing corporate email, and a mismatched recruitment domain. These cues illustrate why independent verification is essential before sharing personal documents or sending funds.',
    signals: [
      {
        id: 'sig-fee-01',
        title: 'Upfront onboarding deposit requested before start date',
        severity: 'critical',
        source: 'Offer Letter',
        summary: 'Requires a refundable equipment registration payment via instant transfer.',
        explanation:
          'Legitimate employers do not require candidates or interns to pay registration, software license, or refundable security fees before receiving payroll. Advance-fee requests are among the strongest indicators of employment fraud.',
        excerpt:
          '"Confirm acceptance by transferring INR 4,500 toward refundable workstation activation within 12 hours."',
      },
      {
        id: 'sig-urgency-02',
        title: 'Compressed acceptance deadline with pressure wording',
        severity: 'moderate',
        source: 'Recruitment Message',
        summary: 'Demands immediate acceptance and warns the slot will be reassigned tonight.',
        explanation:
          'Artificial urgency reduces the time available for candidates to cross-check corporate domains, consult mentors, or review formal employment agreements.',
        excerpt:
          '"Final seat holds for 6 hours only. Reply on WhatsApp once the fee screenshot is uploaded."',
      },
      {
        id: 'sig-domain-03',
        title: 'Domain mismatch between offer letter and claimed corporate site',
        severity: 'critical',
        source: 'Domain Metadata',
        summary: 'Recruitment portal uses an unrelated hyphenated subdomain pattern.',
        explanation:
          'Impersonators frequently register newly created domains containing a recognizable brand keyword alongside words like "careers", "hr", or "fasttrack" to appear affiliated with an established firm.',
      },
      {
        id: 'sig-channel-04',
        title: 'Personal webmail used instead of corporate domain email',
        severity: 'moderate',
        source: 'Recruiter Channel',
        summary: 'All HR correspondence originates from a free personal email address.',
        explanation:
          'While very small early-stage teams occasionally use personal email, an established firm offering formal salaried roles typically conducts written offers through an authenticated corporate domain.',
      },
      {
        id: 'sig-interview-05',
        title: 'No documented live interview or technical screening step',
        severity: 'informational',
        source: 'Compensation Terms',
        summary: 'Formal offer issued immediately after an asynchronous chat questionnaire.',
        explanation:
          'Skipping synchronous verification conversations removes an important safeguard for both employers and applicants, and frequently correlates with mass-sent fraudulent offers.',
      },
    ],
    companyVerification: {
      subject: 'Northbridge Analytics [Demo Entity]',
      overallStatus: 'suspicious',
      summary:
        'Synthetic scenario assumption only — external corporate registry lookup is not performed in this preview.',
      checks: [
        {
          label: 'Corporate Registry Match',
          value: 'Unavailable (requires external lookup)',
          status: 'unavailable',
          detail: 'Actual corporate registry verification requires live backend integration and is not queried here.',
        },
        {
          label: 'Official Careers Listing',
          value: 'Assumed mismatch (synthetic scenario)',
          status: 'suspicious',
          detail: 'Synthetic demonstration assumption: the fictional internship title does not align with the referenced employer portal.',
        },
        {
          label: 'Physical Office Address',
          value: 'Generic city name only (synthetic input)',
          status: 'suspicious',
          detail: 'Demonstration offer text omits suite number, postal code, and registered headquarters details.',
        },
      ],
    },
    recruiterVerification: {
      subject: 'R. Mehta (Unverified Contact)',
      overallStatus: 'suspicious',
      summary: 'Synthetic scenario assumes uncorroborated contact channel; real header checks require backend access.',
      checks: [
        {
          label: 'Email Domain Ownership',
          value: 'Assumed personal webmail (demo)',
          status: 'suspicious',
          detail: 'Synthetic assumption illustrating a mismatch with the claimed corporate domain.',
        },
        {
          label: 'Messaging Channel',
          value: 'Moved to external chat app (demo)',
          status: 'suspicious',
          detail: 'Sample text shifts conversation off email prior to payment instructions.',
        },
        {
          label: 'Public Role History',
          value: 'Unavailable (requires external lookup)',
          status: 'unavailable',
          detail: 'Recruiter affiliation cannot be confirmed without live external verification data.',
        },
      ],
    },
    domainVerification: {
      subject: 'careers-northbridge-fasttrack.example',
      overallStatus: 'suspicious',
      summary: 'Reserved demonstration domain (.example) — fictional placeholder, not a real suspicious website.',
      checks: [
        {
          label: 'Domain Similarity',
          value: 'Hyphenated lookalike pattern (demo)',
          status: 'suspicious',
          detail: 'Synthetic naming pattern illustrating how modifiers are appended around a claimed company name.',
        },
        {
          label: 'Registration Age (Simulated)',
          value: 'Assumed recent registration (demo)',
          status: 'suspicious',
          detail: 'Synthetic assumption only. Actual WHOIS/RDAP age lookup requires external backend verification.',
        },
        {
          label: 'TLS Certificate Status',
          value: 'Unavailable (not queried live)',
          status: 'unavailable',
          detail: 'Browser preview does not perform live DNS or certificate inspection.',
        },
      ],
    },
    recommendedActions: [
      {
        id: 'act-1',
        title: 'Do not send deposits, license fees, or gift cards',
        detail:
          'Pause all financial transfers regardless of promised reimbursements or expiring seat deadlines.',
        priority: 'immediate',
      },
      {
        id: 'act-2',
        title: 'Withhold government-issued IDs and banking details',
        detail:
          'Wait to submit national identification numbers, passports, tax documents, or banking details until the employer is verified independently.',
        priority: 'immediate',
      },
      {
        id: 'act-3',
        title: 'Contact the company through its independently sourced website',
        detail:
          'Search for the organization manually instead of using links or phone numbers inside the offer letter.',
        priority: 'recommended',
      },
      {
        id: 'act-4',
        title: 'Preserve original emails and message screenshots',
        detail:
          'If you already shared information or funds, keep unaltered headers and receipts for reporting to local cybercrime authorities.',
        priority: 'standard',
      },
    ],
    limitations: [
      'This report displays synthetic demonstration data and illustrative scenario assumptions rather than live analysis results.',
      'The illustrative risk score is not a probability of fraud or a validated statistical prediction.',
      'Presence of suspicious signals does not legally prove criminal intent or confirm that a named entity is fraudulent.',
      'Actual external verification—including corporate registries, DNS/WHOIS/RDAP lookups, PyMuPDF OCR, and server-side Gemini analysis—requires connection to the OfferShield FastAPI backend.',
    ],
  },
  {
    id: 'demo-medium-review-02',
    isDemoData: true,
    demoScenarioLabel: 'Sample Scenario · Incomplete Terms & Unverified Agency',
    opportunityTitle: 'Junior Frontend Contractor',
    companyName: 'Cobalt Staffing Partners [Demo]',
    recruiterName: 'D. Kapoor (Staffing Recruiter)',
    recruitmentUrl: 'https://cobalt-staffing.example',
    submittedDate: '2026-12-16',
    analysisType: 'Recruitment Message',
    riskLevel: 'medium',
    illustrativeScore: 49,
    confidenceNote:
      'Illustrative demonstration score only · Not a probability of fraud or a validated statistical prediction',
    executiveSummary:
      'No upfront payment request appears in this demonstration message, which reduces immediate advance-fee concern. However, the end-client employer is undisclosed, compensation ranges sit noticeably above typical entry-level contractor norms, and key contract clauses are absent. Further verification is recommended before agreeing to unpaid trial work.',
    signals: [
      {
        id: 'sig-med-01',
        title: 'Above-market compensation range without scope clarity',
        severity: 'moderate',
        source: 'Compensation Terms',
        summary: 'Lists high hourly pay without specifying deliverable milestones or billing cadence.',
        explanation:
          'Unusually generous compensation paired with minimal role expectations can indicate lead-harvesting, commission-only bait, or a misrepresented contract.',
      },
      {
        id: 'sig-med-02',
        title: 'Undisclosed end-client organization',
        severity: 'moderate',
        source: 'Recruitment Message',
        summary: 'States hiring is for a "stealth fintech client" without naming the legal entity.',
        explanation:
          'Legitimate staffing firms sometimes withhold client names early in screening, but candidates should receive the hiring company name before submitting sensitive information or completing lengthy assessments.',
      },
      {
        id: 'sig-med-03',
        title: 'No formal offer document attached',
        severity: 'informational',
        source: 'Offer Letter',
        summary: 'Only an outreach message was supplied for review.',
        explanation:
          'Without a full contract or written statement of work, termination terms, intellectual property clauses, and payment schedules cannot be checked.',
      },
    ],
    companyVerification: {
      subject: 'Cobalt Staffing Partners [Demo]',
      overallStatus: 'unavailable',
      summary: 'Staffing agency details require independent confirmation.',
      checks: [
        {
          label: 'Corporate Registration',
          value: 'Pending backend lookup',
          status: 'unavailable',
          detail: 'Registry records are not queried in the offline frontend preview.',
        },
        {
          label: 'Payment Dispute Mentions',
          value: 'Not queried live',
          status: 'unavailable',
          detail: 'Reputation signals require connected verification services.',
        },
      ],
    },
    recruiterVerification: {
      subject: 'D. Kapoor (Staffing Recruiter)',
      overallStatus: 'verified',
      summary: 'Email domain format matches the staffing agency domain in this sample.',
      checks: [
        {
          label: 'Domain Alignment',
          value: 'Matches claimed agency domain',
          status: 'verified',
          detail: 'Sender format corresponds with the URL provided in the demonstration input.',
        },
        {
          label: 'Client Authorization',
          value: 'Unconfirmed',
          status: 'unavailable',
          detail: 'Cannot verify third-party mandate without confirmation from the hiring company.',
        },
      ],
    },
    domainVerification: {
      subject: 'cobalt-staffing.example',
      overallStatus: 'unavailable',
      summary: 'Reserved demonstration domain (.example) — fictional placeholder; live DNS and age checks are unavailable.',
      checks: [
        {
          label: 'Lookalike Pattern Check',
          value: 'Standard naming structure (demo assumption)',
          status: 'verified',
          detail: 'Synthetic sample URL follows standard naming conventions; not a real domain check.',
        },
        {
          label: 'Live WHOIS / RDAP Record',
          value: 'Unavailable (requires external lookup)',
          status: 'unavailable',
          detail: 'Active external domain inspection requires the OfferShield FastAPI backend.',
        },
      ],
    },
    recommendedActions: [
      {
        id: 'act-m1',
        title: 'Request the legal entity name and written scope of work',
        detail:
          'Ask the recruiter to identify the contracting company and specify hourly rate, invoicing terms, and payment schedule.',
        priority: 'recommended',
      },
      {
        id: 'act-m2',
        title: 'Decline unpaid speculative assignments exceeding a short sample',
        detail:
          'Protect your time by clarifying whether technical assessments use toy prompts rather than production deliverables.',
        priority: 'recommended',
      },
      {
        id: 'act-m3',
        title: 'Confirm a video interview with the hiring team',
        detail:
          'Speaking directly with a team lead helps confirm project legitimacy before signing any contract.',
        priority: 'standard',
      },
    ],
    limitations: [
      'Demonstration scenario only. Medium risk reflects incomplete verification rather than confirmed misconduct.',
      'Many legitimate agencies operate under confidentiality agreements early in recruiting.',
    ],
  },
  {
    id: 'demo-low-risk-03',
    isDemoData: true,
    demoScenarioLabel: 'Sample Scenario · Consistent Documentation & Standard Terms',
    opportunityTitle: 'Software Engineering Graduate Role',
    companyName: 'Meridian Civic Systems [Demo]',
    recruiterName: 'A. Lin (Campus Recruiting)',
    recruitmentUrl: 'https://careers.meridiancivic.example',
    submittedDate: '2026-12-12',
    analysisType: 'Offer Letter',
    riskLevel: 'low',
    illustrativeScore: 14,
    confidenceNote:
      'Illustrative demonstration score only · Not a probability of fraud or a validated statistical prediction',
    executiveSummary:
      'In this demonstration case, no advance-fee demands, urgency tactics, or suspicious redirection cues appear in the document. Compensation structure, probation clauses, and onboarding timelines align with standard graduate employment agreements. A Low Risk result still does not guarantee legitimacy—independent confirmation remains good practice.',
    signals: [
      {
        id: 'sig-low-01',
        title: 'Standard written offer terms and realistic timeline',
        severity: 'informational',
        source: 'Offer Letter',
        summary: 'Allows 10 business days to review and references signed HR contact channels.',
        explanation:
          'No coercive countdowns, fee conditions, or off-platform payment channels were detected in the sample document.',
      },
      {
        id: 'sig-low-02',
        title: 'Domain structure consistent with recruiter address',
        severity: 'informational',
        source: 'Domain Metadata',
        summary: 'Careers subdomain matches the sample organization domain.',
        explanation:
          'Consistent domain alignment is a positive baseline signal, though sender authentication (SPF/DKIM) must be verified on the backend.',
      },
    ],
    companyVerification: {
      subject: 'Meridian Civic Systems [Demo]',
      overallStatus: 'verified',
      summary: 'Sample corporate identity attributes are internally consistent.',
      checks: [
        {
          label: 'Letterhead & Address Format',
          value: 'Complete corporate details',
          status: 'verified',
          detail: 'Sample letter contains consistent entity naming and office address structure.',
        },
        {
          label: 'External Registry Check',
          value: 'Simulated match (demo)',
          status: 'unavailable',
          detail: 'Live statutory verification is pending FastAPI backend integration.',
        },
      ],
    },
    recruiterVerification: {
      subject: 'A. Lin (Campus Recruiting)',
      overallStatus: 'verified',
      summary: 'Consistent corporate communication pattern in this demonstration sample.',
      checks: [
        {
          label: 'Corporate Email Format',
          value: 'Matches employer domain',
          status: 'verified',
          detail: 'No fallback to personal webmail or anonymous messaging apps detected.',
        },
        {
          label: 'Interview Trail',
          value: 'Two live interviews referenced',
          status: 'verified',
          detail: 'Letter cites prior technical panel and hiring manager discussion dates.',
        },
      ],
    },
    domainVerification: {
      subject: 'careers.meridiancivic.example',
      overallStatus: 'verified',
      summary: 'Reserved demonstration domain (.example) — fictional placeholder illustrating consistent subdomain structure.',
      checks: [
        {
          label: 'Subdomain Alignment',
          value: 'Direct careers subdomain (demo assumption)',
          status: 'verified',
          detail: 'Synthetic assumption illustrating standard enterprise portal naming; not a live lookup.',
        },
        {
          label: 'Live DNS & Security Headers',
          value: 'Unavailable (requires external lookup)',
          status: 'unavailable',
          detail: 'Active DNS, TLS, and SPF/DKIM verification require the OfferShield FastAPI backend.',
        },
      ],
    },
    recommendedActions: [
      {
        id: 'act-l1',
        title: 'Read compensation, notice period, and IP clauses thoroughly',
        detail:
          'Low fraud risk does not replace legal or financial review of restrictive covenants or bond terms.',
        priority: 'standard',
      },
      {
        id: 'act-l2',
        title: 'Reply directly through the official applicant portal',
        detail:
          'Confirm acceptance inside the portal where you originally applied rather than through forwarded attachments.',
        priority: 'standard',
      },
    ],
    limitations: [
      'A Low Risk classification never guarantees an opportunity is genuine or free from contractual risk.',
      'The illustrative risk score is not a probability of fraud or a validated statistical prediction.',
      'This demonstration case uses synthetic assumptions and does not inspect live email SPF/DKIM headers or corporate registries.',
    ],
  },
  {
    id: 'demo-insufficient-04',
    isDemoData: true,
    demoScenarioLabel: 'Sample Scenario · Insufficient Evidence',
    opportunityTitle: 'Part-Time Operations Assistant',
    companyName: 'Not Provided',
    recruiterName: 'HR Team',
    recruitmentUrl: '',
    submittedDate: '2026-12-10',
    analysisType: 'Recruitment Message',
    riskLevel: 'insufficient_evidence',
    illustrativeScore: null,
    confidenceNote:
      'Unscored · Insufficient verifiable evidence to assign a score (not a probability of safety)',
    executiveSummary:
      'There is not enough verifiable information to classify this opportunity as Low, Medium, or High Risk. The sample message omits the legal company name, sender domain, recruitment URL, and written terms. Rather than guessing or producing a misleading score, OfferShield surfaces what evidence is missing and advises gathering it first.',
    signals: [
      {
        id: 'sig-ins-01',
        title: 'Missing legal employer identity and domain',
        severity: 'informational',
        source: 'Recruitment Message',
        summary: 'Short message introduces a generic role with no verifiable organization name.',
        explanation:
          'Without a company name, website URL, or offer document, automated checks cannot distinguish between an informal local posting and an obfuscated scam.',
      },
      {
        id: 'sig-ins-02',
        title: 'No document or link submitted for inspection',
        severity: 'informational',
        source: 'Offer Letter',
        summary: 'Text-only snippet lacked compensation, contract, or sender header metadata.',
        explanation:
          'Uploading an offer letter PDF or providing the recruitment URL enables stronger cross-checking once backend services are connected.',
      },
    ],
    companyVerification: {
      subject: 'Not Provided',
      overallStatus: 'unavailable',
      summary: 'No company name or registration identifier was supplied.',
      checks: [
        {
          label: 'Company Name',
          value: 'Missing from submission',
          status: 'unavailable',
          detail: 'Add the full legal business name to enable verification checks.',
        },
      ],
    },
    recruiterVerification: {
      subject: 'HR Team (Generic Label)',
      overallStatus: 'unavailable',
      summary: 'Generic greeting provides no attributable recruiter identity.',
      checks: [
        {
          label: 'Recruiter Identity',
          value: 'Not attributable',
          status: 'unavailable',
          detail: 'Request a full name and corporate email address before sharing personal data.',
        },
      ],
    },
    domainVerification: {
      subject: 'No URL Provided',
      overallStatus: 'unavailable',
      summary: 'Website or recruitment link field was left blank.',
      checks: [
        {
          label: 'Domain Metadata',
          value: 'Nothing to inspect',
          status: 'unavailable',
          detail: 'Provide the careers page or application URL to evaluate domain authenticity cues.',
        },
      ],
    },
    recommendedActions: [
      {
        id: 'act-i1',
        title: 'Ask the sender for full company details and an official email',
        detail:
          'Request the registered company name, website URL, job description, and interviewer name before continuing.',
        priority: 'recommended',
      },
      {
        id: 'act-i2',
        title: 'Resubmit with the written offer letter or job link',
        detail:
          'Adding document evidence improves the usefulness of deterministic rules and contextual analysis.',
        priority: 'standard',
      },
    ],
    limitations: [
      'Insufficient Evidence is an intentional outcome—it prevents false confidence when key facts are absent.',
      'Do not interpret an unscored report as safe or low risk.',
    ],
  },
];

export const SAMPLE_MESSAGE_HIGH_RISK = `Dear Candidate,

Congratulations! You have been selected for the Remote Data Analyst Intern (Paid) position at Northbridge Analytics. No further interview is required.

To confirm your seat immediately, please complete the refundable workstation activation deposit of INR 4,500 within 6 hours via instant UPI transfer and share the payment screenshot with R. Mehta on WhatsApp.

Offer Portal: https://careers-northbridge-fasttrack.example

Regards,
HR Recruitment Desk`;

export const SAMPLE_MESSAGE_INSUFFICIENT = `Hi there, we found your profile and are hiring a Part-Time Operations Assistant. Flexible hours, remote option. Reply YES if interested and our HR team will send onboarding details.`;
