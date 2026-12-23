"""Local intake policy v2. Fields are relative to the named R4 resource."""
from datetime import date

SPEC = """Duplicate local key|Bundle.entry|Interface|Uniqueness|High|Remove duplicate resources
Invalid authorization use|Claim.use|Intake|Validity|High|Route to the right queue
Patient not resolved|Claim.patient|Registration|Integrity|Critical|Restore the patient link first
Coverage not resolved|Claim.insurance|Enrollment|Integrity|High|Resolve the focal coverage
Beneficiary mismatch|Coverage.beneficiary|Enrollment|Consistency|High|Verify the beneficiary
Inactive coverage|Coverage.status|Enrollment|Validity|High|Confirm active enrollment
Outside coverage period|Coverage.period|Enrollment|Consistency|High|Recheck service dates
Missing evidence link|Claim.supportingInfo|Provider|Completeness|Medium|Link the evidence record
Document subject mismatch|DocumentReference.subject|Privacy|Privacy|Critical|Isolate the document and verify identity
Provider not resolved|Claim.provider|Directory|Integrity|High|Correct the provider ID
Coverage status missing|Coverage.status|Enrollment|Completeness|High|Request coverage status
Missing coverage window|Coverage.period|Enrollment|Completeness|Medium|Supply both dates
Invalid interval or date|Coverage.period|Enrollment|Validity|High|Correct the date format and order
Empty document|DocumentReference.content|Provider|Completeness|Medium|Attach an evidence location
Missing service date|Claim.item.servicedDate|Provider|Completeness|Medium|Add a service date
Duplicate line number|Claim.item.sequence|Intake|Uniqueness|High|Renumber claim lines
Unknown service|Claim.item.productOrService|Intake|Validity|Medium|Map the service category
Requester not resolved|ServiceRequest.requester|Directory|Integrity|Medium|Restore the practitioner link
Order subject mismatch|ServiceRequest.subject|Privacy|Privacy|Critical|Quarantine the clinical order
Condition subject mismatch|Condition.subject|Privacy|Privacy|Critical|Verify condition ownership
Incomplete questionnaire|QuestionnaireResponse.item|Provider|Completeness|Medium|Complete the evidence checklist
Wrong questionnaire version|QuestionnaireResponse.questionnaire|Provider|Consistency|Medium|Use the linked form version
Response link mismatch|ClaimResponse.request|Interface|Integrity|High|Reconcile the response key
Invalid request status|Claim.status|Intake|Validity|Medium|Check request status
Late delivery|Delivery lag|Operations|Timeliness|Low|Review delivery latency
Missing delivery|Bundle.id|Operations|Timeliness|High|Trace the missing batch entry
Duplicate delivery|Bundle.id|Interface|Uniqueness|High|Deduplicate the envelope
Malformed collection|Bundle.entry|Interface|Validity|Critical|Quarantine and request a new bundle
Outdated evidence|DocumentReference.date|Provider|Timeliness|Medium|Obtain current evidence
Source mapping drift|Claim.item.productOrService|Interface|Consistency|High|Compare source and target lines"""
RULES = {}
for n, line in enumerate(SPEC.splitlines(), 1):
    title, path, owner, dim, sev, action = line.split('|')
    RULES[f'R{n:02}'] = dict(issue=title, path=path, owner=owner, dimension=dim,
                              severity=sev, hours={'Critical':4,'High':8,'Medium':24,'Low':48}[sev],
                              action=action, version='2.0', steward='Quality desk',
                              evidence='Revision log and '+path)
SERVICES = ['Imaging','Therapy','Equipment']


def assess(bundle, expected, copies=1, lag=0):
    """Return actionable and separately deferred checks for one envelope."""
    if not copies:
        return ['R26'], []
    flags, pending = set(), set()

    def check(n, failed):
        if failed:
            flags.add(f'R{n:02}')

    check(27, copies > 1)
    check(25, lag > 24)
    try:
        if bundle['type'] != 'collection' or bundle['resourceType'] != 'Bundle':
            raise ValueError
        items = [e['resource'] for e in bundle['entry']]
        ix = {r['resourceType']+'/'+r['id']:r for r in items}
        if len(ix) != len(items):
            return sorted(flags | {'R01'}), []

        def one(kind):
            r, = [x for x in items if x['resourceType']==kind]
            return r

        def resolve(link, kind):
            obj = ix.get(link.get('reference'))
            return obj if obj and obj['resourceType']==kind else None

        c = one('Claim')
        if c['id'] != bundle['id'] or not c['item']:
            raise ValueError
        check(2,c.get('use')!='preauthorization')
        check(24,c.get('status')!='active')
        pt = c.get('patient',{})
        known = resolve(pt,'Patient')
        check(3,not known)
        check(10,not resolve(c.get('provider',{}),'Organization'))
        focal, = [v for v in c['insurance'] if v.get('focal')]
        cov = resolve(focal.get('coverage',{}),'Coverage')
        check(4,not cov)
        lines = c['item']
        check(16,len({x['sequence'] for x in lines})!=len(lines))
        services = [x['productOrService']['text'] for x in lines]
        check(17,any(x not in SERVICES for x in services))
        check(30,services!=expected)
        check(15,any(not x.get('servicedDate') for x in lines))
        if cov:
            check(11,not cov.get('status'))
            check(6,cov.get('status') and cov['status']!='active')
            span = cov.get('period') or {}
            check(12,not span.get('start') or not span.get('end'))
            if 'R12' not in flags:
                try:
                    lo,hi = (date.fromisoformat(span[k]) for k in ['start','end'])
                    days = [date.fromisoformat(x['servicedDate']) for x in lines if x.get('servicedDate')]
                    check(13,hi<lo)
                    if hi>=lo:
                        check(7,any(not lo<=v<=hi for v in days))
                except ValueError:
                    check(13,True)
            if flags & {'R12','R13','R15'} and 'R07' not in flags:
                pending.add('R07')
        else:
            pending.update(['R06','R07','R11','R12','R13'])
        docs = [resolve(d.get('valueReference',{}),'DocumentReference') for d in c.get('supportingInfo',[])]
        check(8,not docs or not all(docs))
        if not any(docs):
            pending.update(['R14','R29'])
        for d in filter(None,docs):
            check(14,not any(v.get('attachment',{}).get('url') for v in d.get('content',[])))
            check(29,(date.fromisoformat(c['created'][:10])-date.fromisoformat(d['date'][:10])).days>90)
        order = one('ServiceRequest')
        check(18,not resolve(order.get('requester',{}),'Practitioner'))
        for n,objs,field in [(5,[cov],'beneficiary'),(9,docs,'subject'),(19,[order],'subject'),(20,[one('Condition')],'subject')]:
            if not known or not any(objs):
                pending.add(f'R{n:02}')
            else:
                check(n,any(o and o.get(field,{}).get('reference')!=pt['reference'] for o in objs))
        qr = one('QuestionnaireResponse')
        check(21,qr.get('status')!='completed' or not any(
            a.get('valueBoolean') is True for item in qr.get('item',[]) if item.get('linkId')=='ready'
            for a in item.get('answer',[])))
        check(22,qr.get('questionnaire')!=one('Questionnaire')['url'])
        check(23,resolve(one('ClaimResponse').get('request',{}),'Claim')!=c)
    except (KeyError,ValueError,TypeError,AttributeError,IndexError):
        return sorted(flags | {'R28'}),[]
    return sorted(flags), sorted(pending)
