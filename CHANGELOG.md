# 0.54.0 — Covers the whole sales job: agent, supervisor, management

## For the salesperson
- **Stage playbooks** (AlphaX Stage Playbook): goal, guidance and a checklist for each Lead stage. The checklist appears
  on the Lead (Playbook panel) as soon as it enters the stage, including stages set by the process. Items can have a due
  date (shown in My Day) and can be **required**; with Settings 4.9 enforcement on, a Lead cannot be moved by hand to a later
  stage until its required items are ticked (Postponed and Lost are always allowed). Starter playbooks for every stage are
  installed once; enforcement starts **off**.
- **Client emails never wait unanswered** (AlphaX Reply Watch): a client email on a Lead / Opportunity / PreLead starts a
  clock in business hours; any reply email or logged follow-up stops it. The owner is alerted after 4 hours, the manager
  after 8 (configurable). "No reply needed" closes it by hand. Shown in My Day.
- **Deal risk** on every open Lead: 0-100 score with plain reasons (idle days, stage over SLA, no next step, quotation
  expiring/expired, client late on a promise, unanswered email, closing date passed). Red/orange note on the Lead.
- **Business-card photos**: Quick Capture reads a card photo with AlphaX AI (set a vision model in Settings 7.1); the photo
  is kept on the record. The AI engine now accepts images (OpenAI-compatible and Ollama).
- **Team booking pages**: "next free person" (any member free; the meeting goes to the free member with the fewest
  upcoming bookings) or "everyone together" (only times all members are free; all attend).
- **Real calendars**: booking pages can also block busy times from people's Microsoft 365 or Google Workspace calendars,
  using the existing Teams / Google Meet connection (only start/end are read; a connection error never takes booking down).
- My Day gains "Client emails waiting for your reply" and "Checklist items due".

## For the supervisor / sales manager
- **Team Cockpit** (AlphaX menu, workspace): per salesperson the pipeline and weighted value, month-to-date won vs target,
  7-day activity (follow-ups, emails, meetings), overdue tasks, missing minutes, late action items, high-risk deals,
  unanswered emails and median reply time. Lists of deals at risk, approvals waiting (Leads and Quotations), unanswered
  client emails and unassigned leads. **Reassign**, **Nudge** and **Coach** (note on the Lead + optional ToDo) in one click.
  "My direct reports only" uses Employee > Reports To.
- **Weekly team summary** to Sales Managers on the first working day of the week.

## For management
- **Sales targets** (AlphaX Sales Target): per salesperson or team, by year, quarter or month (month beats quarter beats year);
  won value, deals won and new leads.
- **Management Cockpit**: won value vs target and the previous period, attainment by salesperson, win rate, sales cycle,
  average deal, new leads, open and weighted pipeline, value at high risk, client email reply time; **quarter outlook**
  (won so far + Commit / Best case / Pipeline weighted, projection, projected attainment, coverage of the remaining target);
  12-month won vs target chart; stage entries; sources (leads, wins, value, win rate); loss reasons; biggest open deals.
  **AI summary** and **Email me this report**.
- **Monthly management pack** emailed on the first working day of each month (last month's results, people, quarter outlook,
  sources, losses), with an optional AI summary. Recipients in Settings 4.9 (default: Sales Managers).
- Win probability per stage is editable (Settings 4.9) and drives the weighted pipeline and forecast.

## Settings & health
- AlphaX CRM Settings ▸ **4.9 Playbooks, Replies, Risk, Targets & Cockpits**; Settings 7.1 **Vision Model**.
- Health Check: targets for this year, playbooks, risk fields, calendar reading errors, and the new background jobs.
- Workspace: My Day, Team Cockpit and Management Cockpit shortcuts.

# 0.53.0 — Booking pages, meeting minutes, smarter lead intake, My Day

Built around how a salesperson actually works a day: plan it, meet prepared, record what was agreed,
never lose a lead, and let clients book you without email ping-pong.

## Booking pages (AlphaX Booking Page)
- Each salesperson has a link (`/book?p=<name>`) where clients pick a free time. One click from My Day creates it.
- Free times respect working hours (own hours, or the CRM business days), minimum notice, gap between meetings,
  days ahead, a daily cap, holidays / non-working days, approved leave (HRMS), and every meeting already in the CRM
  (including repeating ones) plus Desk Events. Visitors see free times only, never what you are busy with.
- **Follow-up ▸ Send Booking Link** on a Lead / PreLead / Opportunity: a personal, signed link with the client's
  details already filled in; the meeting lands on that record.
- A booking becomes an AlphaX Follow-up Schedule: Teams / Zoom / Meet / Webex link, calendar invitation, reminders,
  Event and next follow-up date all as usual. Strangers are matched to an existing Lead by email or mobile, otherwise
  a PreLead is created. The visitor gets a private link to reschedule or cancel (within your notice rules); you get a
  notification and a timeline note.
- Page in Arabic and English, times in the visitor's own time zone, rate-limited, bot trap.

## Meeting minutes, action items, expenses
- On every scheduled follow-up: **Minutes & Action Items** (also from My Day). Minutes, decisions, action items for
  **us** or the **client** with owner and due date, and expenses (travel, fuel, food, lodging…) with a total.
- **Draft with AI**: type quick notes in any language (or use the captured transcript / summary); AI drafts minutes,
  decisions and action items for you to check. Nothing is saved until you save.
- Our action items become **ToDos** on the Lead; closing either closes the other.
- Client commitments are tracked: due or overdue ones remind the Lead owner once a day.
- **Save & Send** emails the minutes to the attendees (client optional) and logs them on the Lead timeline.
  Saving minutes for a past one-off meeting marks it Completed.

## Lead intake engine
- One engine for the intake API, booking pages and Quick Capture: returning contacts (same email, or same mobile in
  any format) are **merged, not duplicated**; only empty fields are filled, staff edits are never overwritten, and the
  owner is told the contact came back.
- **AlphaX Intake Source**: one API key per source (website, ads, card scanner, Zapier/Make), optional HMAC signature,
  PreLead or Lead, round-robin owners, notify owner, retry-safe `request_id`, attachments (e.g. card photos), test
  command. Endpoint: `alphax_crm.api.lead_intake.submit`. The existing `capture` endpoint and token keep working and
  now get duplicate matching too.
- Every request, accepted or refused, is logged in AlphaX Lead Initiation with the reason in plain words.
- **Quick Capture** (Lead and PreLead lists, My Day): paste an email signature, card text or WhatsApp message;
  AlphaX reads the details (AI when on, rules otherwise), warns if the person already exists, and saves.

## My Day
- **My Day** page (Lead / PreLead list ▸ AlphaX ▸ My Day): today's meetings with Join / Briefing / Minutes, meetings
  still missing minutes, CRM tasks due or overdue, actions you owe, what clients promised, new leads nobody has
  contacted yet.
- **Morning email** at 07:30 on working days with the same plan.
- **Briefing before each meeting** (default 60 minutes): who they are, stage, open quotations, open commitments,
  recent follow-ups, last meeting's minutes, plus AI talking points when AI is on.

## Settings & health
- AlphaX CRM Settings ▸ **4.8 Booking, Minutes, Intake & My Day**.
- Health Check ▸ **Booking, Minutes & Intake**: outgoing email, salespeople without a booking page, intake refusals,
  overdue action items, meetings without minutes, background jobs.

# 0.52.3 — Lead approval workflow corrected and simplified

**Lead Approval -CRM: 6 states / 17 transitions → 5 states / 10 transitions, same control.**

Corrected:
- Draft → "Direct Approval" (Sales User) sent Leads for approval **without the data-quality check** (≥ 95). Every route
  into Pending Approval or Approved now passes it.
- "Direct Approval" meant two different things (send for approval / approve) depending on the role. One name per action now.
- Removed rows that did nothing useful: Draft → Reopen for Correction; Draft → Approved twice for the Sales Manager;
  Draft → Confirm Cancellation (bypassing its own request step).

Simplified:
- Cancellation is one Sales Manager action, **Cancel Lead**, from any open state. The Request Cancellation /
  Pending Cancellation / Confirm Cancellation / Keep Lead round trip is gone.
- Returned for Correction → Approve (manager approving without the correction being resubmitted) removed.

Applying it: **AlphaX CRM Settings → Health Check → "Lead approval workflow" → Fix** (System Manager). Leads waiting in
Pending Cancellation move to Pending Approval with a timeline note, so the manager decides there. Users with Sales User
but not CRM Initiator are listed (they used the old Sales User row to send Leads for approval). The definition is
also shipped as `setup/data/Lead_Approval_CRM_simplified.json`. New sites get the simplified workflow.

# 0.52.2 — Quotations only for approved Leads

A quotation can no longer be made for a Lead that the **Lead Approval -CRM** workflow has not approved
(Draft, Pending Approval, Returned for Correction, Pending Cancellation, Cancelled).

- **Blocked on the server** (forms, list, imports by users, REST, the Lead's *Create → Quotation*): when the quotation
  is **created**, when its **Lead is changed**, when it moves to an **approved quotation workflow state**, and when it is
  **submitted**. Covers Quotation To = Lead and quotations made from an Opportunity of a Lead. Quotations to a
  Customer are not affected.
- **Told at once, in Arabic and English:** *Create → Quotation* on an unapproved Lead shows the message instead of
  opening a quotation that cannot be saved; choosing such a Lead on a quotation shows it immediately and puts a red
  note on the form.
- **Settings → 4.6 → Quotation Needs an Approved Lead:** on/off (on by default), which Lead workflow states allow a
  quotation (default `Approved`), and both messages (blank = built-in text; *Preview Messages* shows all three).
- **Old Leads:** Leads created before the Lead workflow existed (blank state) are not blocked. A new Lead with a blank
  state counts as Draft.
- **Existing quotations made too early:** Health Check lists open quotations whose Lead is still not approved. They
  stay as they are but cannot be approved or submitted until the Lead is approved. The 0.52.1 stage catch-up skips
  these Leads (they move to "Quotation" once approved and the quotation is approved/submitted).

# 0.52.1 — Lead Stage moves to "Quotation" when the quotation is approved

**Problem:** the Lead stayed at "Qualified lead" after its quotation was approved. The quotation approval
workflow's **Approved** state keeps the quotation as a draft (it can still be *Reopened for Correction*),
so it is never *submitted* and the submit rule never ran.

**Fixed:**
- **Settings → 4.6 → Quotation Workflow States That Count** (default `Approved`): when a quotation reaches one of
  these workflow states, the Lead moves to "Quotation" exactly as on submission (Lead Status follows, logged on
  the timeline and in the stage log). Submitting still moves it as before. Leads already past Quotation
  (Postponed, Contract Under Signing, Won, Lost…) are never pulled back.
- **Manual "Quotation" pick** now also accepts a quotation approved through the workflow, so the pop-up no longer
  blocks a Lead whose quotation is approved but not submitted. Default message text updated to "approved or submitted".
- **Repair:** Leads already stuck (approved/submitted quotation but stage still earlier) are moved on
  `bench migrate`, by an hourly catch-up job, and by **Health Check → "Leads at Quotation…" → Fix**.

# 0.52.0 — Meeting record: real start / end, who joined, recordings, transcript; invitations on the timeline

**Already captured before this release:** logged follow-ups and calls on the record's timeline, and the
*planned* start / end of a scheduled follow-up.

**Not captured before, now captured:**
- **Meeting Record** on every scheduled follow-up: actual start, end and minutes (next to the planned ones), who
  joined with join / leave times and minutes (colleague or client), recordings, audio, transcript (text kept in
  the ERP), chat, and capture status.
- **From the platform automatically,** for meetings created through a Meeting Connection: read back every hour for
  up to 2 days after the meeting (recordings and transcripts can take a while), or at once with **Fetch now**.
  - **Teams:** attendance report, recordings, transcripts.
  - **Zoom:** past meeting, participants (with times on plans that have reports), cloud recordings, transcript.
  - **Google Meet:** conference record, participants, recordings (Drive) and transcript entries.
  - **Webex:** ended meeting, participants, recordings, transcript.
  - Optional parts that need extra permissions never stop the rest from being captured.
- **By hand:** Log Outcome now asks **when it really started and ended**, pre-filled from the platform when
  captured, otherwise from the planned times. Duration is worked out from them. The platform's own record always
  wins over hand-entered times.
- **Outcome follow-up:** gets the real times and duration and links to its Meeting Record.
- **Recordings stay on the platform,** with the link kept. Optionally a private copy is kept in the ERP
  (Meeting Connection → "Keep a copy of recordings", with a size limit).
- **AI summary** of the transcript (summary, decisions, client concerns, next steps) on demand.
- **Timeline:** the record gets one "Meeting held …" entry (times, who joined, what is available).
- **Invitations and cancellations** sent to attendees now appear as sent emails on the record's timeline.

**Where to see it:**
- the Lead's Follow-ups panel (each meeting shows 🕒 times · 👥 joined · ▶ Recording · 📝 Transcript · Meeting
  record);
- the Meeting Record window, opened from the panel, the Schedule Follow-up window, the scheduled follow-up form
  and the follow-up form.

**Settings:** Meeting Connection → After the Meeting:
- capture on / off;
- keep transcript text;
- keep a copy of recordings, and the largest copy size.

The setup help lists the extra permissions each platform needs for capture. The Health Check reports meetings
that could not be read back.

**Fix:** completing a meeting no longer risks cancelling it on the platform.

# 0.51.1 — The follow-up is the reference of its scheduled follow-up; change the next date there

- **Follow-up Reference** on every scheduled follow-up: the follow-up it was booked from. It sits at the top of
  the form next to the Lead, is set once, and is filterable. It also shows in the Schedule Follow-up window and
  on the cards in the Lead's Follow-ups panel ("From follow-up FU-…").
- **Change the next step on the follow-up.** Edit Next Follow-up Date / At / Via / Next Action on the follow-up
  and save:
  - the scheduled follow-up moves with it (same length); reminders reset; the Teams / Zoom / Meet / Webex
    meeting and the invitation are updated;
  - clearing the date cancels it;
  - a date with nothing booked books one.
- **Change it on the schedule instead:** the follow-up's date, time and via are updated too, so both always show
  the same.
- **Follow-up form:** a note shows what is booked, when and via what, with Open Scheduled Follow-up / Join (or
  Schedule Follow-up when nothing is booked), Open Lead and Open record.

# 0.51.0 — Separate Log Follow-up and Log a Call, schedule from either, and Teams / Zoom / Meet / Webex connections

**Follow-up menu:** Log Follow-up, Log a Call, Show Follow-ups, and **Schedule Follow-up at the bottom**. The panel
on the Lead uses the same order.

**Two separate jobs**
- **Log Follow-up:** emails, WhatsApp, meetings, visits, SMS, other. Calls are no longer in its list. Outcomes:
  Completed, Replied, No Response, Interested, Not Interested, Rescheduled, Callback Requested.
- **Log a Call:** calls only, with direction, call outcome (Connected, No Answer, Busy, Left Voicemail …) and
  duration.
- Both are saved as follow-ups (one history on the Lead) and both can book the next step.
- **Log outcome** of a scheduled follow-up opens Log a Call when it was a call, and Log Follow-up otherwise.

**Save & Schedule Follow-up** in both dialogs: saves what happened, then opens Schedule Follow-up for the next
step (the one just booked, or a new one if no date was picked). A follow-up scheduled this way is linked back to
the follow-up it came from.

**Meeting Connections** (new; Settings → 4.7, or the workspace)
- One record per platform (Microsoft Teams, Zoom, Google Meet, Webex), with step-by-step setup on the form and
  **Test Connection**. System Manager only; secrets are stored encrypted.
- In Schedule Follow-up, a connected platform shows "Create the meeting automatically". On save, AlphaX creates
  the real meeting and fills in the join link. When the time, title, agenda, attendees or repeat change, it
  updates the meeting. On cancel, a platform change or unticking, it cancels it.
- **Teams:** Microsoft Graph app; the event sits in the host's Outlook calendar.
- **Zoom:** Server-to-Server OAuth app.
- **Google Meet:** service account with domain-wide delegation.
- **Webex:** access token, renewed automatically with a refresh token.
- **Repeats:** repeating follow-ups become repeating meetings; "every working day" follows the CRM's working days.
- **Host:** the organizer hosts in their own account when they have one on the platform (same email); otherwise
  the connection's default host does.
- **Invitations:** Teams, Google and Webex can send (and update / cancel) the invitations themselves. AlphaX then
  skips its own .ics. Zoom always uses AlphaX's invitation.
- **Failures never block saving:** the problem is shown, kept on the follow-up with a "Try again" action, and
  reported in the Health Check, along with untested or failing connections.

# 0.50.1 — Fix: Lead toolbar missing Follow-up, Create and Action after updating

**What happened.** After 0.50.0, browsers kept running the previous cached copy of AlphaX's shared desk scripts,
while the Lead form script was already new. The form called a helper the old copy did not have
(`alphax_followup_menu`). That one error stopped the rest of the Lead toolbar (Follow-up ▾, Activity Monitor,
the AI actions) and, because Frappe runs a form's scripts in sequence, ERPNext's own **Create ▾** and
**Action ▾** menus as well.

**Fix**
- The shared scripts are now loaded with a fingerprint of their contents (`…/alphax_call.js?v=…`). Every change
  gives a new address, so browsers and proxies always fetch the current copy after an update.
- Lead, Opportunity, PreLead and the Lead list now guard every AlphaX part. If a helper is missing, the user
  sees one "AlphaX CRM was updated — press Ctrl + Shift + R" note and the form carries on. Any error stays in
  the browser console and can no longer hide ERPNext's menus.

# 0.50.0 — Follow-ups in one place, on the Lead

**One place.** Everything about following up a Lead now lives on the Lead, in a **Follow-ups** panel at the top of
the "Follow-ups & Activities" tab (Lead, Opportunity, PreLead):
- **Header:** Lead Owner, next follow-up date and last activity.
- **Overdue:** follow-ups that ended with no outcome logged.
- **Coming up:** scheduled follow-ups with Join / Open / Log outcome.
- **History:** every call, email, WhatsApp, meeting and visit, filterable by channel, with the next step each
  one booked.
- **Lead view:** the panel also shows what was logged on that Lead's Opportunities and PreLead.

**Linked to the Lead.** Follow-ups and scheduled follow-ups carry a Lead link, set automatically (also from an
Opportunity or PreLead) and filled in for existing records on migrate. The Lead's Connections tab lists both.

**One menu.** Lead, Opportunity and PreLead have a single **Follow-up ▾** menu: Schedule Follow-up, Log
Follow-up, Log a Call, Show Follow-ups. On the Lead, View ▾, More ▾ and the loose buttons are gone. AI actions
(including Ask AI and Email Drafts) sit under **AlphaX AI ▾**; Data Quality and Activity Monitor under **AlphaX ▾**.

**One way to record, one way to plan.**
- **Log a Call** is now a follow-up with channel Call. Calls appear in follow-up history and reports and can book
  the next step. Calls logged earlier still show in the panel.
- **The next follow-up** (date, time, via Call / Teams / Zoom / Meet / Webex / WhatsApp / Email / visit) is booked
  automatically as a scheduled follow-up with the default reminders (pop-up + email). This replaces the separate
  ToDo, so there is one reminder system. Switch: Settings 4.7 "Book Every Next Follow-up Date With Reminders".
- **Schedule Follow-up** opens over the record as a dialog (Teams-style) instead of a separate page; reminders and
  the panel open the same dialog. The 0.49 page is removed on migrate.

**Health Check (Settings → Run Health Check)** has a new Follow-ups section:
- **Checks:** the panel is installed, the reminder job is registered, reminders are not running late (scheduler
  / workers), follow-ups are linked to their Lead, upcoming next dates have reminders, overdue scheduled
  follow-ups, and open Leads with nothing planned.
- **One-click fixes:** install the panel, link follow-ups to Leads, and book reminders for next dates logged
  before this release.

# 0.49.0 — Schedule follow-ups like a Teams meeting, with pop-up and email reminders

**Schedule Follow-up screen** (button on Lead, Opportunity and PreLead; also in the workspace)
- Laid out like a Teams / Outlook new meeting: title, internal attendees (users) and external attendees (client
  emails; the record's email is offered), **Start time / End time** with date, time, **All day** and **Time zones**,
  **Make recurring** (daily, every working day, weekly, monthly; every N; until a date), platform (Microsoft Teams,
  Zoom, Google Meet, Webex, phone, WhatsApp, on-site, other), meeting link with Open, location, regarding (record,
  name, Lead Owner), reminders, attachments, invitation and details.
- **Email the invitation:** a calendar invitation (.ics, opens in Outlook / Teams / Google) with the attachments.
  It is sent again when the time or link changes, and a cancellation goes out when the meeting is cancelled.
  Internal attendees get the ERP link and Lead Owner; clients get a clean invitation with no internal links.
- **Log Outcome** from the meeting opens the familiar Log Follow-up dialog, linked to the meeting. A one-off
  meeting is then Completed; a repeating one stays scheduled.
- Log Follow-up has a new tick: **Schedule it as a meeting**. It opens the screen on the next follow-up date.
- New **AlphaX Follow-up Schedule** list (Overdue / Scheduled / Completed / Cancelled) and **Calendar** view, which
  shows every occurrence of a repeating meeting. Each meeting also keeps a calendar Event that appears on the
  record's Activities tab. The next occurrence becomes the record's next follow-up / contact date.

**Reminders**
- Per meeting, any number of reminders (at start, 5/10/15/30 minutes, 1/2 hours, 1/2 days or 1 week before), each
  as a **pop-up in the ERP** and/or an **email**. They go to the organizer, the Lead Owner (switchable) and internal
  attendees, and are checked every minute.
- The pop-up shows the countdown, platform, regarding, agenda and attachments, with **Join**, **Open meeting**,
  **Log outcome**, **Snooze** (5 min – 1 hour) and **Dismiss**. Closing it snoozes 5 minutes. Pop-ups missed while
  logged out appear at the next login, and also land in the bell. When the tab is in the background (and the
  browser allows), a system notification shows too.
- Reminder emails carry the Join button, the meeting link in the ERP, the record link and the Lead Owner.
- A meeting booked or moved inside a reminder window reminds once, immediately. Moving a meeting withdraws the
  pop-ups for the old time, and saving again never repeats a reminder already shown.

**Settings → 4. Stages & Follow-up → 4.7 Follow-up Scheduling:** default platform, default duration, default
reminders, remind the Lead Owner, invitation ticked by default.

# 0.48.0 — Lead Owner on every activity, document links in every notification

**Lead Owner on activities**
- **AlphaX Follow-up** and **AlphaX Stage Transition Log** have a **Lead Owner** field: set automatically, shown in
  the list and usable as a filter. For an Opportunity or PreLead it is the owner of the Lead it came from, else
  the record's own owner. Existing rows are filled in on migrate. The value is the owner at the time of the
  activity, so history stays correct after a Lead is reassigned.
- Calls and follow-ups written to the timeline end with a "Lead Owner: …" line. Follow-up reminders (ToDo) name the
  Lead Owner.
- The **Activities** tab on Lead, Opportunity and PreLead shows the Lead Owner above the activities. The Lead's
  last-activity indicator and **Follow-up History** show it too.
- **Daily Follow-up Report** and **Follow-ups Due** have a Lead Owner column.

**Document links in notifications**
- Every AlphaX email and in-app notification ends with a link to each document it is about (the Lead and, when
  different, the Quotation / Opportunity) plus the Lead Owner. This is added at send time, so edited Email
  Templates and messages queued before the upgrade include it too. A link already in the text is not repeated.
- The five Frappe Notifications (AlphaX New Lead Alert, Follow-up Due, Lead Pending Review, Returned for
  Correction, Approved) get the same Lead Owner line and link, added once on migrate.
- New Email Template variables: {{ lead_owner }} and {{ lead_owner_name }}.

# 0.47.0 — The same Status, Date and field filters on every report

- **All 23 AlphaX CRM reports** now get, after their own filters: **Lead Stage** and **Lead Status** (pick several),
  the report document's own **Status** on Opportunity and Quotation reports, **Date Based On** (any date field:
  Created On by default, Expected Closing, Won Or Lost Date, Creat Date …) with **From / To**, and the extra fields
  you configure.
- Lead filters also work on Opportunity, Quotation, follow-up and transition reports through the Lead each record
  came from (directly, via the Customer created from it, via its Opportunity, or from its PreLead).
- **AlphaX CRM Settings → 9. Reports & Data → 9.2 Report Filters & Fields:** switches for the Status and Date filters,
  and the Extra Report Fields table now has **On Document** (Lead / Opportunity / Quotation / PreLead) and **Report**
  (blank = every report). Any Link, Select, Check or text field can become a filter without code.
- BI reports apply the filters through their shared Lead lookup, so funnels, charts and summary cards follow them.
- Daily Follow-up Report and Lead Source Performance say which common filters were applied. On Lead Source
  Performance they narrow the Lead columns only.
- The Activity Monitor and Owner Activity Summary drop their old extra-field boxes, which never reached the server.
  The same fields now come through the common filters.

# 0.46.0 — Quotation and Lost Quotation are set by the process only

- **Quotation** is still set automatically when a quotation for the Lead is submitted. A user who picks it by hand
  (Lead Stage, Lead Status "Prospect", list quick edit, Kanban, AI suggestion, REST) is stopped unless the Lead
  already has a linked quotation (submitted by default; drafts can be allowed in Settings). This still lets a Lead
  go back from Postponed to Quotation when its quotation exists.
- **Lost Quotation** can no longer be picked by hand at all. It is set by AlphaX AI → Confirm Lost Quotation or
  Set as Lost on the quotation. The message offers a Confirm Lost Quotation button, and "Apply Suggested Stage"
  for an AI suggestion of Lost Quotation opens the same dialog.
- The Lead form checks the choice at once, shows the message in Arabic and English (the user's language first)
  and puts the previous stage back. The save is checked again on the server, so list edits and Kanban drags
  get the same message.
- **AlphaX CRM Settings → 4. Stages & Follow-up → 4.6 Process-Controlled Stages:** on/off switch, what a manual
  Quotation needs, and the four messages (Quotation / Lost Quotation × English / Arabic), with
  {{ lead }}, {{ lead_name }} and {{ stage }} available. Migrate fills them with the default wording once; a blank
  message falls back to the built-in text. *Preview Messages* shows both as users will see them.
- Leads already at either stage stay editable. System moves, data imports and migrations are not affected.

# 0.45.1 — AlphaX CRM

Aligned release metadata and the Desk heading with the candidate version. The candidate includes webhook and intake hardening, conversion permission checks, follow-up report changes, and configurable SLA hour counting. Its migration selects 24 hours per working day for previously business-hours-only sites. Select Business hours only after migration to retain the previous timing.

# 0.45.0 — Sales desk and executive analytics

Sales worklist, exception resolution and assignment, recipient-specific delivery receipts, user-attributed action history, executive performance, expected-close forecasts, weekly movement and quotation families. See [the guide](docs/Sales_Desk_0_45.md) for scope, metric definitions and staging acceptance.

# 0.44.0 — Approved Lead workflow

See docs/Approved_Lead_Workflow.md for the requirement comparison, changes, release assumptions and staging tests.

# Changelog — AlphaX CRM Automation

All notable changes to `alphax_crm`. Versions follow the app version in
`alphax_crm/__init__.py`, `hooks.py` (`app_version`) and `setup.py`.

## [0.43.0] — 2026-11-02
### Email wording and on/off switches in the front end
- **New: AlphaX CRM Settings → 1. General → 1.2 Emails & Notifications.** One row per notification AlphaX sends (19):
  who gets it, when, **On** (off = not sent, logged as Skipped), **Email** (off = in-app bell only) and its
  **Email Template**. *Preview With Latest Lead* shows the subject and body rendered with real data.
- **The wording now lives in Email Templates** ("AlphaX - New lead", "AlphaX - WF-04 Validity notice", …), editable in
  Settings → Email Template, Jinja variables listed on each row ({{ lead.lead_name }}, {{ quotation_no }}, {{ link }} …).
  Arabic works. Install/migrate only creates what is missing; edits are never overwritten. A template with a mistake
  falls back to the built-in wording and writes an Error Log, so reminders never stop.
- Every email now ends with a link to the Lead / Quotation.
- Removed old, unscheduled notifier code (tasks.run_stage_sla_rules, run_postponed_followups, run_lost_quotation_digest,
  quotation._notify_approvers), replaced in 0.41 by the business-hours rules.
- Fix: a Holiday List ending on 1 January now asks for that year's list (was the year after).

## [0.42.4] — 2026-11-01
### One-click fixes: next year's holidays, and fields the browser filled in
Seen on a live site: Holiday List 2026 held only Friday/Saturday and ends on 31 December; the browser's password
manager had typed the AI server URL into WhatsApp Phone Number ID and National Address API URL, and the AI key into the
National Address API Key.
- **Public holidays → Fix** creates next year's Holiday List (e.g. 2027) with the weekly offs (the days that are not AlphaX
  working days), Founding Day (22 Feb), Eid al-Fitr and Eid al-Adha (4 days each, dates estimated from the Hijri calendar
  and labelled "(estimated, confirm)") and National Day (23 Sep). Offered when the list in use ends within 90 days.
- **The calendar moves on by itself:** when the list in use ends, AlphaX continues with the list that follows it
  (2026 → 2027) for working days, reminders and escalations. Nothing to switch on 1 January.
- A list with only weekly offs gets a second Fix: **add the KSA public holidays** to it.
- **Fields filled in by the browser → Fix**: Health Check flags an e-mail or the AI server URL in an ID/URL field, and the
  AI API key reused in another service's secret (without showing it), and clears them in one click.
- The settings page now tells browsers and password managers not to autofill it, so this doesn't happen again.

## [0.42.3] — 2026-11-01
### AlphaX CRM Settings page: one tab per step of the sales process
The 28 sections on one long page are now 9 numbered tabs, in the order a lead moves through the process:
1. General (working days, holidays, notifications) · 2. Lead Capture · 3. Lead Quality · 4. Stages & Follow-up ·
5. Quotations & Approvals · 6. Closure · 7. AI Setup · 8. AI Tools · 9. Reports & Data.
- Sections are numbered (1.1, 2.1 …). Settings sit in two balanced columns; mapping and rule tables run full width below them.
- Postponed stage settings moved next to Stage Progression; the Lost Quotation stage name moved to Closure.
- Advanced sections (National Address, server setup, Cloudflare Access, AI governance, accounting dimensions) are collapsed.
- No field was renamed or removed: existing values, reports and automations are unchanged.

## [0.42.2] — 2026-11-01
### Public holidays: use the Company's Holiday List, and check what is in it
Seen on a live site: a Holiday List existed (set on the Company) but AlphaX reported "No Holiday List", and the list
held only Friday/Saturday weekly offs, so Eid and National Day would still count as working days.
- **Public Holidays** empty in AlphaX CRM Settings now falls back to the default Company's **Default Holiday List**.
- Health Check says which list is used and where it comes from, and warns when the list has only weekly offs
  (no Eid / National Day), when it ends within 60 days (create next year's list), or when it has already ended.
  When all is well it shows the next public holiday.

## [0.42.1] — 2026-11-01
### Self-test no longer blames the model for a dropped server or tunnel
Seen on a live site: a Cloudflare quick tunnel returned 502, then 530, and the Fast Model was marked Failed.
- An outage (HTTP 5xx, 401/403/429, connection error or timeout) stops the test and shows **Server unreachable**
  with the reason and what to do. The model's earlier verdict is kept and nothing is paused.
- A short warm-up call loads the model before the timed checks, so a cold start is not a failure.
  Checks use the AI Timeout setting.
- AI server errors are one readable line (`HTTP 530 — Cloudflare Tunnel error — the tunnel is down…`) instead of
  a raw HTML page, everywhere in AlphaX.
- Health Check now flags: a temporary `trycloudflare.com` quick tunnel; a Fast Model larger than the main model;
  a main model under 7B; a Cloudflare Access Client ID that is not a service-token ID (often browser autofill).

## [0.42.0] — 2026-11-01
### Open models for AI Assist: guide, discovery, self-test, GPU server kit
- **Open Models Guide** (AI Assist button, and in the setup-script dialog): 12 open models with licence, GPU
  size, Arabic quality, context, Ollama tag, vLLM name and tool parser, and what each suits in AlphaX (all AI
  features, light use as Fast Model, data centre). **Use as Model / Use as Fast Model** fill the field.
- **Find Models on Server**: reads Ollama `/api/tags` or OpenAI-compatible `/v1/models`, labels models the
  guide knows, flags free tiers, one click fills Model or Fast Model. System Manager only; the saved API key
  is only sent to the server it was saved for.
- **Model self-test** (Test Model / Test Fast Model): structured JSON, Arabic spelling, Ask AI planner (tool
  choice) in English and in Arabic, using AlphaX's real prompts. Passed / Partial / Failed is stored with a
  fingerprint of server type, address, path and model; any change resets it to Not tested.
  - main model Failed → automatic AI paused (classification, next best action, intent detection, quotation
    reminders, sequences, Ask AI planning) with a clear message; reviewed writing tools keep working;
  - Fast Model Failed → not used, the main model takes over.
- **Presets**: Ollama (self-hosted), vLLM (self-hosted), AlphaX GPU server kit, OpenRouter (hosted open models).
- **Free tiers** (OpenRouter `:free`, `openrouter/free`): flagged *Free tier · External*; PII always masked;
  blocked in KSA Data Residency Mode even when the host is allowed; Health Check warning while selected.
- **Health Check**: model and Fast Model self-test results (Failed = problem, Partial / Not tested = warning),
  guide match, free-tier use.
- **GPU server kit** `deploy/gpu-server/`: Docker Compose with Ollama or vLLM profiles behind Caddy (automatic
  HTTPS, API-key check, only chat + model list forwarded, model management 404), `.env.example`, `check.sh`,
  bilingual setup guide.
- Setup script: new **Large (qwen3.8:27b)** size for a 24 GB GPU. New installs default to `qwen3.8:27b`.
- Docs: `docs/OPEN_MODELS.md` (English + Arabic).

## [0.41.0] — 2026-10-28
### Audit against the approved Lead workflow spec (A, WF-01…WF-07, C) — gaps closed, bugs fixed, health check
See **SPEC_COMPLIANCE.md** for the requirement-by-requirement result and how each was tested.

**Fixed after an independent code review (robustness at production scale)**
- Cancelling a quotation and **Set as Lost** no longer let ERPNext change the Lead Stage unnoticed
  (cancel and update-after-submit skip `validate`; the stage is now stashed in `before_cancel` and recovered
  from AlphaX's own transition log). Set as Lost with another quotation still open keeps the Lead's stage
  *and* status, and every outcome is logged.
- **WF-04** now also follows quotations ERPNext has already flipped to *Expired*: the T0 alert for weekend
  expiries and the T+3 escalation could never fire before. T-2 counts working days (a quotation valid till
  Sunday is reminded on Thursday). T+3 is skipped when someone acted after the expiry ("if no action").
- **WF-05** evaluates every SLA rule on its own: a day-4 approver notice that fell on a Friday is sent on
  Sunday instead of being swallowed by a later follow-up; repeated reminders measure idle time from the
  previous reminder. A later reminder to the same people on the same morning supersedes an older one (logged).
- **Go-live date**: Leads that were already at a stage before 0.41 start their SLA clock at installation, so
  the first 08:00 run does not send thousands of "overdue" reminders.
- **Scale**: the 08:00 rules run as separate jobs on the long queue (1 h timeout), page through all Leads
  (no 5,000 cap), commit per Lead; composite index on the stage-transition log.
- System stage moves update `modified`, so a form opened earlier cannot silently write the old stage back.
- Old Leads with a legacy stage (Open, Replied…) stay editable after a quotation/opportunity exists.
- Quotation save/submit can no longer fail because of a notification error.
- **Confirm Lost Quotation** checks Lead write permission, refuses closed Leads and follows the same
  "other open quotation" rule as Set as Lost.
- Notifications with no recipient are retried next day (not burned); failed emails retry 3× an hour apart.
- WF-03 confirmations respect business hours (spec C). Activity detection no longer ignores real comments
  that merely start with "AlphaX". Lost-quotation digest counts *new* leads from the transition log.
  Holiday look-back extended to 30 days (long Eid breaks). Scoring sees the real stage. The manual repair
  tool no longer treats cancelled quotations as lost.

**Fixed — existing behaviour that broke the approved flow**
- **ERPNext core silently overwrote Lead Stage.** Core `Lead.set_status()` runs on every save and forces
  "Quotation" once a quotation is submitted, "Opportunity" once an opportunity exists and "Converted" once a
  Customer is created. A Lead moved to *Contract Under Signing* was saved back as *Quotation*; creating the
  Customer for *Won* pushed it to *Converted*. AlphaX now keeps the stage the user chose (Lead save, Quotation
  submit/cancel, Opportunity and Customer saves).
- **WF-01 could be bypassed** by list-view quick edits / Kanban drags (the check relied on an in-memory "before"
  value that those paths do not fill). It now reads the stored stage.
- **System notes counted as sales activity**: AlphaX's own "AlphaX SLA: …" comments and the Postponed
  placeholder follow-up reset "last activity", so the *second* reminder and the approver alert never fired.
- **Direct stage changes were not logged**, so SLA day counts started from the Lead's creation date.
- **SLA reminders were missed** if the job did not run on the exact day (weekends); now "on or after", once.
- **Cancelling a quotation to amend it** pushed the Lead to *Lost Quotation*. Only *Set as Lost* does now, and only
  when no other open quotation remains.
- **Notification setup failed on every migrate** on sites without the "AlphaX Lead Reviewer" role.

**Added — spec items that were missing or partial**
- **A**: Lead Stage ↔ Lead Status mapping in both directions with the 9 approved rows (the old seed mapped
  Lead → *Qualified lead*). Existing sites still on the old seed are upgraded automatically.
- **WF-01**: only approved stages are selectable and accepted; new/imported leads start at *Lead*; legacy values
  (Open, Replied…) continue from the start.
- **WF-02**: Quotation existence check on entering *Quotation* (direct, via the Customer, via the Opportunity):
  immediate alert to owner and assignees, reminder after 24 working hours, escalation after 72; approvers are
  told whenever an agent creates (and submits) a quotation.
- **WF-03**: confirmation email + in-app to Lead Owner and creator with No., Date, Valid Till, Amount, Lead;
  earlier-stage Lead moved to *Quotation* and logged; Valid Till mandatory on Lead quotations.
- **WF-04**: daily 08:00 on working days: T-2 reminder + AI-drafted client follow-up (no activity) or validity
  notice (activity); T0 alert to owner and Sales Manager; T+3 escalation proposing *Lost Quotation*, which the
  user confirms (**Confirm Lost Quotation**); improved daily lost-quotation digest (new since last working day,
  totals, top reasons).
- **WF-05**: Postponed requires choosing a Next Contact Date (form prompt) and creates the next follow-up with
  that date; Contract Under Signing follow-up repeats every 3 days, approver on day 4, escalation day 10, alert when
  the Expected Closing Date passes; reminders pause while *Returned for Correction*.
- **WF-06**: *Lost Quotation* requires a linked quotation marked Lost with a reason.
- **WF-07**: **AI Lead Brief** (history, last interaction, open items); **intent detection** on inbound client
  emails (interested / revision / postpone / rejected / ready to sign) with a suggested stage the user applies with
  **Apply Suggested Stage**; follow-up drafts in the lead's language; next best action notifies instead of writing
  ToDos (AI write limits).
- **C**: one notifier for every rule: in-app + email through the ERPNext email account, logged on the Lead
  timeline (as *Automated Message*, never counted as activity); working days Sun–Thu, business hours, optional
  Holiday List, messages outside hours queued to the next opening; unique key Lead + Rule + Reference + Trigger
  Date; **AlphaX Automation Log** records rule, lead, recipients, time and result. The two always-on Frappe email
  notifications (New Lead Alert, Follow-up Due) are replaced by business-hours equivalents.
- **Health Check** (AlphaX CRM Settings → Run Health Check): 40+ checks on runtime, configuration, data and AI,
  with one-click fixes for stage options, mapping, transitions and SLA rules.

## [0.40.0] — 2026-10-28
### Added — AlphaX AI: stronger engine, writing tools (spell check + translate), Sales AI
**1. AI engine (`alphax_crm/ai/engine.py`).** Every AI call (lead classification, first-reply draft,
opportunity brief, Ask AI, and the new features) now goes through one gateway:
- **AI Server Type**: Ollama *or* any OpenAI-compatible server (LocalAI, vLLM, LM Studio, a company gateway).
  Existing sites keep working: the type is detected from the saved Chat Path.
- **Structured output**: a JSON schema is sent to the server so small local models return valid JSON.
- **Optional Fast Model** for writing tools, **Max Answer Length**, **Disable Model Thinking** (reasoning models).
- **AI Governance (PDPL)**: KSA Data Residency Mode (private-network or Allowed AI Hosts only), email/phone
  masking that is restored in the answer, a daily token limit, and **AlphaX AI Log** (feature, user,
  record, model, status, tokens, latency, optional excerpts; retention purge). Settings shows usage today.
- Test AI Connection understands both server types and checks the fast model is installed.

**2. Writing tools on CRM forms (`alphax_crm/ai/writing.py`, `public/js/alphax_ai_writing.js`).** A small
**✦ AI** button on text fields (Lead, Opportunity, PreLead, Smart Lead, Follow-up, Quotation, Customer,
Prospect, Contact, Email Draft, ToDo, Event; configurable): Check spelling, **Translate to Arabic / English**,
Improve wording, Make more formal, Shorten. Results open in a side-by-side preview with Replace,
Add Below Original (translations) or Copy; nothing changes until the user clicks.
**Arabic + English spell check while typing** (Suggest with Apply / keep / add-to-dictionary, or
Auto-correct with Undo). Safety rules enforced in code: only word-level spelling fixes are applied;
numbers, codes, abbreviations, links, names and dictionary terms are never changed; HTML formatting is kept;
translation protects codes/emails/phones/URLs/brand terms and warns if a value is lost or a number changes.
Address, contact and technical fields are excluded.
**AlphaX AI Term**: one list that is both the spell-check dictionary and the translation glossary
(preferred Arabic/English wording, or Keep As Is for brands).

**3. Ask AI answers in Arabic or English.** New *Answer in* choice (Same as my question / English /
العربية), remembered per browser; Arabic answers display right-to-left.

**4. Sales AI (`alphax_crm/ai/sales.py`).** On the Lead form, **AlphaX AI** menu:
- **Next Best Action**: concrete next step, channel and date from the lead's history, follow-ups and
  quotations, saved to new AI fields plus a ToDo for the lead owner. AlphaX's rule-based Lead Score and the
  salesperson's own Next Contact Date are never overwritten. Optional: run for new leads, when a lead
  replies, and a daily refresh of quiet leads.
- **Research Website**: company brief from the lead's own website (blocks internal network addresses).
- **Draft Follow-up Emails**: a 1-6 email sequence (English or Arabic) as **AlphaX Email Draft** records;
  each must be **approved** before it is sent on its scheduled day; pending ones are cancelled automatically
  when the lead replies.
- **Quotation expiry watch** (daily): ToDo for the owner before a submitted quotation expires, optionally with
  a drafted reminder email; **Draft Expiry Reminder** button on Quotation.

### Fixed
- Version numbers aligned to 0.40.0 in `setup.py`, `VERSION` and the README.

## [0.39.0] — 2026-10-11
### Added — "Lead performance" screen built from the design mockup (first tab of /alphax-bi)
One period-driven report replacing the separate Daily / Weekly / Monthly summaries:
period pills (Daily, Weekly, Monthly, Quarterly, Half-yearly) + **Report through** date; KPI cards (New leads
with YoY, Total stage entries, Won / Lost with win rate, Quotation value with average); **Stage entries**
(distinct leads per destination stage); **same-period comparison with the previous 3 years** (same
calendar period and elapsed days; weekly uses the same Sunday-based week number); **Combined summary**
table with YoY and "No data" for years with no history; **current open pipeline** by stage; **stage aging**
(avg / max days since the latest stage entry); **quotation value by payment type** (Payment Terms Template);
**lost reasons**. Every existing filter applies (Sales Person, Source, City, Country, Business Unit,
Sub Service) plus new **Status** and **Current stage**.
Extras beyond the mockup: Lead-to-Won cohort funnel with step conversion, auto-written Key insights,
click-through drill-down to the contributing leads (opens the Lead), summary CSV export with the
selected filters and windows, Print, animated bars, light/dark mode.
New API: `alphax_crm.api.lead_performance` (get_lead_performance, get_lead_drill, get_lead_options).

## [0.38.0] — 2026-10-11
### Added — website version of the dashboard (/alphax-bi), Sub Service cascades from Business Unit
**1. Website dashboard at `/alphax-bi`** (a Frappe Web Page, created/refreshed automatically on migrate).
Tabs for each of the 7 reports plus the Pivot Explorer, a shared filter bar (dates, Business Unit,
Sub Service, Sales Person, Source, Country, City), and a **Graphical effects** panel: chart type
(bar/line/pie/doughnut/polar/radar), colour theme, flat/gradient/3D-shadow style, animation speed,
legend position, value labels, grid lines, rounded bars, light/dark page. Choices are remembered in the
browser. Needs a logged-in Sales User / Sales Manager / System Manager (it reads the same secured API).

**2. Sub Service now depends on Business Unit in every report filter**, exactly like the Lead form's
"lead sub clases" script: choosing a Business Unit reloads the Sub Service list for that unit and
clears the old pick.

**3. Business Unit / Sub Service now also read the "Lead Business Unit" child rows** on the Lead form
(a lead matches if its own field OR any child row has the value; with both filters, one row must
match both), and fill blanks in grouping/pivot from the first child row.

## [0.37.0] — 2026-10-11
### Added — Sub Service filter and a Pivot Explorer (Power BI-style) tab
**1. Sub Service filter (`custom_sub_service`)** on all 7 BI reports and the dashboard. The list
follows the Lead form's own rules: on the dashboard it narrows to the chosen Business Unit; it also
includes any values already in use.

**2. "Pivot Explorer" tab on the AlphaX BI Dashboard.** Pick Rows, Columns (optional), Measure
(Leads / Won / Lost / Win Rate %) and Chart type (bar, line, pie, donut, percentage); it draws the
chart plus a heat-shaded pivot table with totals, follows the shared filter bar, and has a
"Download CSV" button. Dimensions: Sales Person, Source, City, Country, Business Unit, Sub Service,
Lead Stage, Lead Status, Company Type, Industry, Created Month/Year (only those that exist on the site).

**3. Dashboard banner wording** changed to plain language ("One screen for all AlphaX BI reports.
Set the filters once and every tab updates together.").

## [0.36.1] — 2026-10-11
### Fixed — dashboard stuck on "Loading…", and Business Unit now uses the real field
**1. Dashboard showed only "Loading…" and no data.** My "Last updated" timestamp line used a
string helper Frappe doesn't have, which threw a JS error before any KPI/chart/table was drawn.
Replaced with plain text concatenation.

**2. Business Unit filter now uses `custom_business_line_` ("Service Need").** The earlier
`custom_business_lead_unit` is a *child-table* field (rows of "Lead Business Unit") -- it has no
column on tabLead, which is why it kept raising "Unknown column". Every BI report, the dashboard
and the API now filter/group on the real Lead column `custom_business_line_`; the dropdown lists
its declared options plus any values in use.

## [0.36.0] — 2026-10-11
### Added — "grand presentation" dashboard upgrade, real-value filters, and the Lead Tracker XLSX rebuild
**1. AlphaX BI Dashboard (Desk Page) redesign.** Each of the 7 report tabs now
carries its own accent color, cascading from the tab dot through its KPI
cards and chart/detail cards (via CSS custom properties), so each report
reads as one coordinated block instead of an undifferentiated row of blue
tiles. Added a gradient hero banner at the top of the page with a
"Last updated" timestamp that refreshes on every reload, refined card/table
styling (hover states, rounded accent borders), and fixed switching tabs to
correctly restore that tab's own status message.

**2. Country filter — real Link field.** Added to all 7 report `.js` files
and the Dashboard, as a proper searchable "Country" Link field (Frappe's
built-in Country doctype), alongside the existing Lead dimension filters.

**3. Business Unit filter — dropdown of real values in use.** "Business
Unit" (`custom_business_lead_unit`) has no master doctype to link against
(it's a plain field, not backed by a standalone list), so instead of a
free-text guess it's now a Select populated at load time from
`get_business_unit_options()` — a new whitelisted method returning the
distinct, non-blank values already on this site's Leads. Wired into all 7
reports (via each report's `onload`) and the Dashboard (via
`page.fields_dict`).

**4. Lead Tracker BI Report workbook, rebuilt.** The standalone
`Lead_Tracker_BI_Report.xlsx` reference workbook (delivered earlier in this
engagement) has been refreshed: Business Unit (renamed from "Business
Line" to match the live CRM field) and a new Country dimension are now
real filters on the Report tab, each with its own current-period breakdown
table and chart (sections 10 and 11), and every other filter (Sales
Person, Source, City, Status) now also narrows those two breakdowns, for
consistency with the rest of the report. All 3,149 formulas recalculate
clean (0 errors). This is a standalone sample/demo workbook with synthetic
data (not a live export) — see its "How To Use" tab.

## [0.35.1] — 2026-10-08
### Fixed — 0.35.0 broke on a real run; 3 issues from your screenshots/reports
**1. "Unknown column 'custom_business_lead_unit'" again, on 4 reports
(Lead Stage Tracker, Quotation Value by Business Unit, Sales Person
Performance, Source Performance).** This is a *different* bug than the one
0.34.2 fixed, even though the error message is identical. The earlier fix
checked `meta.has_field()` -- whether the field is *declared* (DocType
JSON or a Custom Field record) -- and assumed that meant the actual MySQL
column exists. On this site it doesn't: there's a Custom Field record for
"custom_business_lead_unit" (so `has_field()` says yes), but the database
migration that was supposed to add the real column to `tabLead` never
completed (most likely blocked by the "AlphaX Business Unit" DocType issue
below, which can abort a migrate partway through) -- so the column itself
was still missing, and every query touching it crashed exactly as before.
`business_unit_field()` in `crm/bi_report.py` now also checks the live
table's actual columns (`frappe.db.get_table_columns("Lead")`), not just
the declared metadata, before trusting the field is usable. If the field
is genuinely missing, every report falls back the same way 0.34.2 already
set up (filter ignored / "(not set)" grouping) -- now it also falls back
correctly when the field is declared but the column itself isn't there.

**2. "AlphaX Business Unit is not a valid parent DocType for AlphaX
Business Unit" / "No permission for AlphaX Business Unit" / "Not
permitted".** These three were all one mistake on my part: every new BI
report's "Business Unit" filter was set up as a Link field pointing at
"AlphaX Business Unit" -- but that DocType is a **child table**
(`istable: 1`, used only as rows inside AlphaX Smart Lead's own
"Business Units" table, with no permissions of its own), not a
standalone, listable master. A Link field has to search/list its target
doctype as you type, and Frappe refuses to do that for a child-table
doctype queried on its own -- which is exactly where all three of those
messages come from. There was never going to be a working dropdown here:
a Lead's Business Unit isn't a single linkable record on this site's data
model, it's a table of them (possibly several per Smart Lead). Changed
the "Business Unit" filter on all 7 BI reports and the BI Dashboard from
a Link to a plain text field that matches whatever value is actually
stored in `custom_business_lead_unit` -- no more querying that DocType at
all from the filter bar.

**3. "The image should be from date and to date with 1 month back from
today's date default."** Fair -- "Period Type" + "As Of Date" needs
picking an *as-of* day and then a bucket size, which isn't obvious, and a
report opened cold could land on "Daily" (today only) and look broken
(all zeros). Added explicit **From Date** / **To Date** filters to all 6
period-based BI reports and the BI Dashboard, defaulting to one month
back through today, so opening any of them cold now shows real data
immediately. When both are filled in, they're used exactly as given
(no snapping to week/month/quarter boundaries); clear either one and the
report falls back to the original Period Type + As Of Date behavior, so
nothing that already relied on that is broken. (AlphaX Pipeline Aging BI
is unaffected -- it only ever reads a single "as of" date, by design.)

## [0.35.0] — 2026-10-08
### Added — Pipeline Aging date selection, 3 new BI reports, and a master BI Dashboard
**1. AlphaX Pipeline Aging BI now has an "As Of Date" filter.** Previously
it only ever showed the pipeline as it stood right now; it can now
reconstruct how the pipeline looked on any past date, by replaying each
Lead's full "Lead Stage" transition history from AlphaX Stage Transition
Log up to that date (taking the latest transition at or before it, per
Lead) rather than just reading today's live `status`. A Lead created after
the As Of Date is excluded outright. A Lead that existed by then but has no
logged transition at or before it (created before this app started
tracking transitions, or never touched since) is assumed to have still
been on "Lead" (the default stage for a new Lead) — the report says so
explicitly, and surfaces how many leads relied on that assumption as its
own report-summary card, so it's never silently guessing.

**2. Three new BI reports**, same period/compare engine and filter bar as
the existing 4 (`crm/bi_report.py`):
- **AlphaX Stage Conversion BI** — how many Leads moved into vs. back out
  of each stage during the selected period ("Entered" / "Exited" / "Exit
  Rate %"), read straight off AlphaX Stage Transition Log's own
  `from_value`/`to_value` columns. Exit Rate is explicitly labeled a
  period-aligned activity ratio, not a same-cohort lifetime conversion
  rate (a Lead that entered near the end of the period hasn't had time to
  exit yet) — the report says so in its own message rather than
  overclaiming. Also reports top-line "Lead-to-Won %" / "Lead-to-Lost %".
- **AlphaX Sales Person Performance BI** — New Leads / Won / Lost /
  Quotation Value / Win Rate, one row per Sales Person, for the period.
- **AlphaX Source Performance BI** — the same breakdown, one row per Lead
  Source, plus a Conversion % column.
Both performance reports share a new `bi_report.grouped_performance()`
helper rather than duplicating the per-dimension tally logic twice.

**3. A new "AlphaX BI Dashboard" page** (Desk page, under the AlphaX CRM
module, same roles as the reports: Sales User/Sales Manager/System
Manager) unifying all 7 reports behind one shared filter bar (As Of Date /
Period Type / Compare Mode / Years Back / Sales Person / Source / City /
Business Unit) and a row of tabs — one tab per report, each showing that
report's own KPI summary cards, chart and detail table. One server call
(`alphax_crm.api.bi_dashboard.get_bi_dashboard_data`) fetches every
report's output at once by calling each report's own `execute()` function
directly — there is exactly one implementation of each metric (the report
itself); the dashboard never recomputes anything separately, so it can't
drift out of sync with what running the report directly shows. If one
report's query fails (e.g. a site-specific customization issue), only that
tab shows an error — the other six still render normally.

All 7 reports and the dashboard dispatcher were verified against the
synthetic-data test harness (`bi_test/run_tests.py` — see repo notes),
including filter combinations and compare-mode scenarios, before shipping.

## [0.34.2] — 2026-10-08
### Fixed — 2 more issues surfaced by a real run against the live site
Testing 0.34.1 on the real site (not synthetic data) surfaced two more
problems the earlier fix didn't cover:

**1. The 4 old "(BI)" reports from 0.34.0 were still broken after
updating to 0.34.1.** 0.34.1's rename fixed the *new* report files, but
Frappe's standard-report sync keys off name, so it never touches or
removes an *old*, now-orphaned Report record whose name changed in the
fixture. The old "AlphaX Lead Stage Tracker (BI)" etc. records were still
sitting in the Report list, each still pointing at a module that no longer
exists, so opening one of the old names (e.g. from a bookmark, or the
sidebar not yet refreshed) still threw the exact same `ModuleNotFoundError`
as 0.34.0. Added `cleanup_renamed_bi_reports()` to `setup/install.py`,
run from `after_migrate()`: deletes the 4 old-named Report records if
present. Idempotent, a no-op on a site that never had 0.34.0.

**2. `pymysql.err.OperationalError: Unknown column 'custom_business_lead_unit'`.**
This is a real bug, not a stale-record issue: that fieldname came from this
app's own `crm/smart_lead.py` default Smart-Lead field-mapping table, and I
treated it as a guaranteed column without confirming it actually exists on
this site's Lead doctype — it doesn't. Every query/filter touching that
field now goes through a new `bi_report.business_unit_field()` check
(`meta.has_field()` first, matching this app's own established defensive
style elsewhere in the codebase) before referencing the column at all:
- **AlphaX Lead Stage Tracker BI**, **AlphaX Pipeline Aging BI**, **AlphaX
  Lost Reason Breakdown BI**: the Business Unit filter is simply ignored
  when the field doesn't exist — no crash, everything else unaffected.
- **AlphaX Quotation Value by Business Unit BI**: this report's whole
  purpose is grouping by that field, so instead of crashing it now groups
  every row under a single "(not set)" bucket and says plainly in the
  report's message that the field wasn't found and how to add it (via
  Customize Form, or by pointing Smart Lead Field Mapping at whichever
  field this site actually uses for Business Unit).

Also hardened the standalone test harness itself: it was too lenient
before (a plain Python dict tolerates a missing key; a real MySQL
`SELECT` on a nonexistent column does not), which is exactly how this
bug got shipped in 0.34.0/0.34.1 without being caught. It now simulates
"Unknown column" the same way a real site would, against a Lead schema
that deliberately omits `custom_business_lead_unit` — all 4 reports were
re-verified against it and no longer crash.

## [0.34.1] — 2026-10-08
### Fixed — all 4 new BI reports failed to open ("ModuleNotFoundError")
Every report added in 0.34.0 was named with a trailing "(BI)", e.g. "AlphaX
Lead Stage Tracker (BI)". Frappe derives a report's Python module path from
its `report_name` by lowercasing it and turning spaces/hyphens into
underscores — but it does **not** strip other punctuation, so "(BI)" was
carried through literally into `alphax_lead_stage_tracker_(bi)`, which can
never be a valid Python module name (parentheses aren't legal there) and
could never match this app's actual file `alphax_lead_stage_tracker_bi.py`.
Opening any of the 4 reports failed immediately with
`ModuleNotFoundError: No module named 'alphax_crm.alphax_crm.report.alphax_lead_stage_tracker_(bi)'`.

- Renamed all 4 reports to drop the parentheses (now plain "... BI"):
  AlphaX Lead Stage Tracker BI, AlphaX Pipeline Aging BI, AlphaX Lost Reason
  Breakdown BI, AlphaX Quotation Value by Business Unit BI.
- The 4th report's folder/file names also didn't match its own display name
  (`alphax_quotation_value_by_unit_bi` vs. "...by **Business** Unit (BI)")
  — a second, independent instance of the same class of bug. Renamed the
  folder and files to `alphax_quotation_value_by_business_unit_bi` to match.
- Re-ran the full synthetic-data test harness against the renamed files to
  confirm the fix didn't disturb the underlying logic — same results as
  0.34.0, including the Δ%-vs-zero fix from that release.

If you'd already tried opening these in 0.34.0 and bookmarked/pinned them,
re-pin from the Report List after updating — the report names changed.

## [0.34.0] — 2026-10-08
### Added — live "Lead Stage Tracker (BI)" report family, backed by the real database
Same unified design as the standalone Lead Tracker BI Excel workbook (one
Period Type selector — Daily/Weekly/Monthly/Quarterly/Half-Yearly/Yearly —
plus an optional comparison against last year, 1-3 years back), now built
as four live Frappe reports instead of a spreadsheet, so the numbers are
always the real current pipeline, not a snapshot someone has to re-export.

New shared engine, `crm/bi_report.py`: the period-window math (identical
boundaries to the Excel version — verified against it), the comparison-mode
math (Same Period Last Year / Same Quarter Last Year / Full Last Year), and
the dimension-filter plumbing every report below shares.

New reports (Report List → search "BI", or Sales User/Sales Manager/System
Manager roles):
- **AlphaX Lead Stage Tracker (BI)** — the main funnel: New Leads + a count
  for every Lead Stage actually configured on this site (read live from
  Lead's `status` field options — not a hardcoded stage list, so it stays
  correct if the stage list is ever extended), each with a current-vs-
  comparison count, Δ and Δ%. Summary cards: New Leads, Won, Lost,
  Quotation Value (submitted Quotations only). Filterable by Sales Person,
  Source, City, Business Unit.
- **AlphaX Pipeline Aging (BI)** — live snapshot: how many Leads are sitting
  in each stage right now, and the average/oldest number of days they've
  been there (time since each Lead's last Lead Stage transition, logged
  automatically in AlphaX Stage Transition Log since 0.3x; falls back to
  the Lead's creation date for one that's never transitioned).
- **AlphaX Lost Reason Breakdown (BI)** — lost-reason counts for the
  selected period, anchored on the native `won_or_lost_date` field (set by
  WF-06 Closure Controls), with the same comparison option.
- **AlphaX Quotation Value by Business Unit (BI)** — submitted Quotation
  value for the period, grouped by Business Unit (`custom_business_lead_unit`
  on the linked Lead). Grouped by Business Unit rather than "payment type"
  (the original Excel spec's grouping) because this app has no payment-type
  field on Quotation — Business Unit is the real, confirmed dimension that
  does exist, used honestly rather than inventing a field that isn't there.

All four were checked against synthetic data with a standalone test harness
(not just "the recalculation didn't error" — the actual counts/sums were
hand-verified against the raw data, the same discipline used for the Excel
version), including a real bug this caught and fixed before shipping: a
comparison-period count of zero for a stage/reason/business-unit was being
read back as `None` (Python dict `.get()` with no default) and wrongly
treated as "no comparison configured", blanking out Δ/Δ% instead of
showing a real 0 baseline.

### Notes for pointing this at a pivot/BI tool instead
Nothing above requires a spreadsheet: every report is a plain Frappe Script
Report, so it also shows up as a normal data source for the Report View's
own Group By/pivot controls, for a Frappe Dashboard (Number Cards +
Dashboard Charts can point at AlphaX Stage Transition Log / Lead / Quotation
directly), or for an external BI tool connected straight to the site's
database — the AlphaX Stage Transition Log table is the one to point a BI
tool at for stage-movement history; Lead and Quotation cover the rest.

## [0.33.1] — 2026-10-06
### Added — one-off repair for Leads already stuck on "Quotation"
Not a new bug: `guard_quotation_lead_stage` (added in 0.33.0) was confirmed
switched **off** in a live site's AlphaX CRM Settings export, so the guard
had never actually run there. Even once it's switched back on, the guard
only fires the next time something touches a Lead's linked Quotation — a
Lead whose Quotation already went Lost/cancelled before the toggle was on
stays stuck on "Quotation" until someone reopens that Quotation.

- New whitelisted `crm/quotation.backfill_lead_stage_for_lost_quotations()`:
  scans every Lost or cancelled Quotation against a Lead, and for any whose
  Lead is still sitting on "Quotation", re-runs the same correction used by
  the live guard. Idempotent, System-Manager-only, runnable once via
  `bench --site <site> execute alphax_crm.crm.quotation.backfill_lead_stage_for_lost_quotations`.
  Runs regardless of the guard_quotation_lead_stage toggle — a deliberate
  one-off repair, not the automatic guard.

## [0.33.0] — 2026-10-06
### Fixed — Lead Stage snapping back to "Quotation" after a deal is lost
Root cause confirmed to be core ERPNext, not this app: `Quotation.update_lead()`
— called from core's own `on_submit()`, `on_cancel()`, and
`declare_enquiry_lost()` ("Set as Lost") — always ends with
`frappe.get_doc("Lead", self.party_name).set_status(update=True)`. That core
method has no concept of this app's custom Lead Stage values (Lost
Quotation / Lost with reason / Won / Postponed / Contract Under Signing /
Qualified lead); it only knows "a Quotation exists against this Lead", so it
unconditionally forces Lead Stage back to the generic "Quotation" value —
even a Quotation that was just submitted as Lost or cancelled. This is a
long-standing core limitation (frappe/erpnext#4956), and it happens via a
direct `db_set()` on the Lead that bypasses this app's own Lead `validate()`
hooks (and therefore `stage_flow.py`) entirely, so nothing already in this
app could have caught it — confirmed reproducing with `auto_set_stage_from_status`,
`stage_flow_enabled`, and `closure_controls_enabled` all turned OFF.

- New `crm/quotation.guard_lead_stage()`, hooked onto Quotation's
  `on_submit`, `on_cancel`, `on_update` and `on_update_after_submit` (every
  point core calls `update_lead()` from, including the plain `self.save()`
  inside `declare_enquiry_lost()`). Fires only once the deal is actually
  off (`Quotation.status == "Lost"` or cancelled) and the linked Lead's
  stage was just reset to the generic "Quotation" value; corrects it to the
  configured "Lost Quotation" stage, stamps Won/Lost Date if blank, and
  leaves a comment on the Lead explaining the correction for audit. Leaves
  any other Lead Stage value alone — it only undoes this specific core
  behavior, never a deliberate manual choice.
- New **AlphaX CRM Settings** toggle `guard_quotation_lead_stage` (default
  on), in Closure Controls (WF-06), with a description naming the exact
  core behavior being guarded against. Defaulted on for existing sites via
  `ensure_closure_defaults()`.
- Does not touch a normal Quotation submission that's progressing the deal
  forward — "Quotation" is the correct Lead Stage for that case, and core
  setting it is working as intended there.

## [0.32.0] — 2026-10-06
### Fixed — Lead Stage snapping back to "Quotation", and editable fields losing data on review
Two independent bugs reported by staff, both in how a Lead's fields get
silently rewritten on save, not on anything a user does wrong.

**Lead Stage reverting on any save that isn't a full form save**
`crm/lead.py`'s `_sync_stage_from_status()` (Lead Status -> Lead Stage
automation) only meant to act when Lead Status itself changed, guarded by
comparing against `doc.get_doc_before_save()`. That's only populated on a
full form load-then-save — a quick edit from the list view (the Lead Stage
dropdown shown directly in the list), a Kanban drag, or a bulk "Edit" never
populates it, so the guard read Lead Status as "just changed" on every such
save and re-ran the mapping, overwriting whatever Lead Stage had just been
picked by hand (snapping it back to "Quotation" for any lead whose Lead
Status is "Prospect" — the shipped default mapping — no matter which stage
was actually chosen).
- Fix: read the previous Lead Status with a direct `frappe.db.get_value()`
  instead, which is reliable across every save path, not just the form.

**Editable fields silently reverting to the linked Prospect's data**
`first_name`, `lead_owner`, `custom_prelead_job_title`, `company_name`,
`city` and `custom_lead_city` on Lead are `fetch_from` fields pulling from
the linked AlphaX Prospect / Lead City record, with `fetch_if_empty` left
off (Frappe's default). That setting re-fetches and overwrites the field
from its source on *every* save of the Lead, even one a staff member has
since edited directly — so the next save by anyone, commonly an approver
opening the record to review it, silently wipes the edit. No error, no
trace — exactly the "data disappears when the approver reviews it"
behavior staff reported.
- Fix: new `crm/utils.ensure_fetch_if_empty()`, applied to all six fields
  via `setup/install.fix_fetch_overwrite_fields()` (run from both
  after_install and after_migrate, self-healing like
  `ensure_select_option`/`sync_lead_stage_options`). Each field still
  auto-fills while blank; it no longer overwrites a value someone has
  since typed in by hand. `business_division` (fetch_from `business_line`)
  is deliberately left alone — it's read-only, so always mirroring its
  source there is correct, not a bug.

## [0.31.0] — 2026-10-01
### Fixed — WF-06 closure controls duplicated fields already on the Lead form
0.30.0's "Closure Controls (WF-06)" section added four new custom fields
(`alphax_contract_status`, `alphax_won_lost_date`, `alphax_lost_reason`,
`alphax_lost_detailed_reason`) without checking that this site's Lead
doctype already carried the same four things on native fields:
`custom_contract` (Contract), `won_or_lost_date` (Won Or Lost Date), and
the core "Lost with reason" transition's own `lost_reason` (Link to Lead
Lost Reason) / `detailed_reason`. Result: two closure sections on the Lead
form, and the "Enter details" dialog from the core Lost-with-reason
transition popping up on top of our own section asking for the same
Contract/Won-or-Lost-Date/Lost-Reason/Detailed-Reason values a second time.

- `setup/install.py`: removed the duplicate field definitions from
  `setup_custom_fields()`; `crm/stage_flow.py`'s WF-06 enforcement
  (`_enforce_won`/`_enforce_lost`) now reads the native fields
  (`custom_contract`, `won_or_lost_date`, `lost_reason`, `detailed_reason`)
  instead.
- New `retire_duplicate_closure_fields()`, run from `after_migrate`: for
  sites that already have the legacy fields, copies any data on them onto
  the native fields (creating a matching **Lead Lost Reason** record for a
  legacy free-text reason if none exists) without overwriting anything
  already filled in on the native side, then deletes the four legacy
  Custom Fields and their section/column break. Idempotent — once the
  legacy fields are gone it's a no-op on every later migrate.
- `crm/tasks.py`'s Lost Quotation digest now reads `lost_reason` instead of
  the retired `alphax_lost_reason`.
- AlphaX CRM Settings' Closure Controls (WF-06) section description updated
  to name the actual native field labels instead of "the Lead form's own
  Closure Controls section" (which no longer exists).

## [0.30.0] — 2026-09-30
### Added — WF-02/03 quotation notifications, WF-05 stage SLA engine, Postponed follow-up seeding, Lost Quotation digest
Extends Phase 1 with the pieces of WF-02/03/05 that don't depend on the
Lead↔Quotation link (still phase 2) — plus a full rework of the customer's
requested revisions to the original spec. Every rule here is configured in
AlphaX CRM Settings, not hardcoded, including one setting that resolves an
open question from the original review: **Approver Role** (default "Sales
Manager") now defines what "Approver"/"Sales Manager" means everywhere this
app notifies one, in one place.

**WF-02/03 — Quotation submit notification**
- New `crm/quotation.py`, hooked to core Quotation's `on_submit`: every
  submitted Quotation notifies every user holding the Approver role, with
  the amount, party and submitter — independent of any Lead link, so it
  works today, not after phase 2.
- Toggle: `notify_approvers_on_quotation` (default on).

**WF-05 — Configurable per-stage SLA engine**
- New child doctype `AlphaX Lead Stage SLA` (Stage, Days In Stage, Notify
  [Lead Owner / Approver / Both], Only If No Activity, Label) and a new
  `stage_sla_rules` table — one row per reminder or escalation milestone,
  any number of rows per stage. "Days in stage" is measured from the Lead's
  most recent transition into that stage (AlphaX Stage Transition Log),
  falling back to its creation date if it started there.
- New scheduled job `run_stage_sla_rules` (daily) fires each milestone
  exactly once (deduped via a Notification Log existence check, so re-runs
  never double-send — the "no duplicate reminders" control the spec's
  General Controls section asks for).
- Seeded defaults implement the customer's requested revisions directly:
  - **Lead**: two-stage reminder — Day 3, then Day 7 (4 days after the
    first), both to the Lead Owner — replacing the original Day 1
    reminder / Day 3 escalation.
  - **Interested**: Day 3 reminder (owner), Day 7 escalation (Approver) —
    unchanged from the spec.
  - **Qualified lead**: Day 5 reminder (owner), Day 10 escalation
    (Approver) — unchanged.
  - **Contract Under Signing**: Day 3/6/9 follow-ups (owner), a dedicated
    **Day 4 Approver check-in** (the customer's new addition, unconditional
    — not gated on "no activity"), and the original Day 10 escalation.

**WF-05 — Postponed handling**
- New scheduled job `run_postponed_followups`: on a Postponed Lead's Next
  Contact Date (or `postponed_default_revisit_days`, default 30, after
  entering the stage if no date was set), reminds the Lead Owner; if it's
  overdue with no activity since, also alerts the Approver — the customer's
  requested addition ("notify Sales Managers if no comment has been added").
- New `crm.lead._seed_postponed_followup`: the moment a Lead enters
  Postponed, an empty **AlphaX Follow-up** record is created automatically
  (no next-follow-up date set) so there's something to fill in and track —
  closing the gap the customer flagged ("we don't have it right now").
  Won't create a second one while a blank one is still pending.

**Daily Lost Quotation digest**
- New scheduled job `run_lost_quotation_digest`: every Approver gets one
  daily list of every Lead currently at the configured "Lost Quotation"
  stage (owner + lost reason), so a closed-lost deal doesn't just vanish
  from view. Toggle: `lost_quotation_digest_enabled`.

**Known simplification, flagged rather than silently assumed:** "activity"
for the no-activity checks above is this app's existing
`alphax_last_activity` signal (any Communication, Comment, or status
change) — not yet the fuller WF-04 qualifying-activity list (meeting/event,
CRM note, closed ToDo), which needs those integrations built out first.
Also, Frappe's `daily_long` scheduler (used here, matching every other job
in this app) runs once every 24 hours but not pinned to a specific clock
time — the spec's "08:00 Riyadh time" for quotation follow-ups isn't
enforced yet; a `cron`-based hook would be needed for that, flagged for
phase 2 alongside the Quotation link itself.

## [0.29.0] — 2026-09-30
### Added — Approved Lead Workflow, Phase 1: Stage Progression Control (WF-01) + Closure Controls (WF-06)
First phase of implementing the "A. APPROVED LEAD WORKFLOW" spec, scoped
deliberately to the two self-contained, highest-compliance-value, lowest-risk
pieces (per the earlier review): stopping a Lead Stage from skipping steps,
and requiring the right fields before a Lead can be closed Won or Lost.
Every open design question from that review is resolved as an
**admin-configurable setting**, not a hardcoded assumption — per instruction,
so AlphaX CRM Settings, not code, is what defines the actual rules.

**WF-01 — Stage Progression Control**
- New child doctype `AlphaX Lead Stage Transition` (From Stage / To Stage,
  plain Data fields — deliberately not Select, to never repeat the 0.28.0
  option-mismatch bug class) and a new `stage_transitions` table on AlphaX
  CRM Settings: only a Lead Stage change matching a listed From→To pair can
  be saved; anything else is treated as skipping a step and blocked with a
  clear message. An empty table disables the check entirely (fail-open,
  same posture as the Data Quality Gate before its first rule).
- Seeded on install/migrate with the spec's own diagram (Lead → Interested
  → Qualified lead → Quotation → Postponed / Contract Under Signing → Won /
  Lost with reason / Lost Quotation) — the *starting point*, fully editable
  afterward with no code change.
- New `stage_flow_bypass_roles` setting (default: System Manager, Sales
  Manager) lets specific roles correct a Lead directly, for the exceptions
  every approved flow eventually needs.
- Enforced in `crm.lead.validate()` (`crm/stage_flow.py`), so it can't be
  bypassed by editing the field directly — unlike a client-side check.

**WF-06 — Closure Controls**
- Four new fields on Lead (new collapsible "Closure Controls" section):
  **Contract** (Select: Blank/Signed), **Won/Lost Date**, **Lost Reason**,
  **Detailed Reason**.
- A Lead cannot be saved at the configured "Won" stage unless Contract is
  the configured signed value, Won/Lost Date is set, and — unless turned
  off — a Customer record exists linking back to this Lead (created via the
  Lead's own "Create > Customer").
- A Lead cannot be saved at a configured "Lost" stage (default: "Lost with
  reason", "Lost Quotation") unless Lost Reason, Detailed Reason and
  Won/Lost Date are all filled in.
- Which stage value means "Won", which mean "Lost", and what "signed"
  means are all settings (`won_stage_value`, `lost_stage_values`,
  `contract_signed_value`) — renaming a stage later doesn't need a patch.
- The "linked Quotation must be marked Lost" half of the "Lost Quotation"
  rule is intentionally NOT included yet — there's no Lead↔Quotation link
  in the app at all (that's WF-02/03/04, phase 2). Closure still requires a
  reason today; the quotation cross-check follows once that link exists.

Not yet built (next phases, as scoped in the original review): the
Quotation link (WF-02–04), the shared business-hours/SLA engine (WF-05),
and the AI intent/scoring additions (WF-07).

## [0.28.0] — 2026-09-30
### Fixed — Lead save blocked past "Qualified lead" / on "Won" (production, irsaa.muftaah.com)
Root cause, confirmed live from the exact error text (`Lead Stage cannot be
"Qualified lead". It should be one of "Lead", "Open", "Replied",
"Opportunity", "Quotation", "Lost Quotation", "Interested", "Converted", "Do
Not Contact"`): `setup/install.py`'s seeded default Lead Status -> Lead
Stage mapping (`_default_lead_stage_map`) names Lead Stage values —
"Qualified lead", "Postponed", "Contract Under Signing", "Won", "Lost with
reason" — that were never added as options on Lead's native `status` Select
field. The automation in `crm.lead._sync_stage_from_status` tries to write
one of these into `status` the moment an agent's Lead Status choice maps to
one of them, and Frappe's own core Select validation rejects it outright —
this is what was surfacing as "the system refuses to save," for every user,
for every Lead Status past the first couple of pipeline stages.

- New `crm.utils.ensure_select_option(doctype, fieldname, value)`: adds a
  value to a Select field's allowed options via a Property Setter (the same
  mechanism Customize Form itself uses) if it's missing, and clears the
  doctype cache. No-ops once the option already exists.
- `crm.lead.sync_lead_stage_options(settings)`: walks every row of Lead
  Stage Map and ensures each target value is a legal `status` option.
  - Runs on `after_install/after_migrate`, right after the map is seeded —
    fixes this on every existing site the next time it deploys/migrates.
  - Runs on every **AlphaX CRM Settings** save (new `on_update` hook) — so
    typing a brand-new stage name into the mapping table just works
    immediately, with no separate Customize Form step and no waiting for a
    migrate. This is the general fix, not a one-off patch: it's what makes
    Lead Stage Map safely admin-configurable at all.
  - Also runs defensively inside `_sync_stage_from_status` itself, right
    before every automatic stage write, as a last-line guard against the
    mapping and the field ever drifting apart again.
- The new Property Setter is added to `hooks.py`'s exported `fixtures`
  (scoped narrowly to `Lead.status`'s options — not every Property Setter on
  the site).

No mapping values changed — "Qualified lead", "Won", etc. are exactly what
was configured; they just needed to actually be legal `status` values, which
they now are, automatically, on this deploy's migrate.

## [0.27.0] — 2026-09-29
### Added — Secure Remote Access for AI Assist (named tunnel + Cloudflare Access)
0.26.0 fixed "Ask AI" so it reliably opens; testing it live then surfaced the
next real gap: the AI backend call itself was failing, because there is no
network path from Frappe Cloud into a machine on an office LAN — reaching a
laptop/network-hosted Ollama instance necessarily means *something* is
reachable from the internet. The quick tunnel (`*.trycloudflare.com`, already
generated by the existing setup script in `api/ai_setup.py`) is fine to prove
that out, but it's a bare, unauthenticated public URL that rotates on every
restart — not something to run AI traffic through long-term.

Added a "Secure Remote Access" section to **AlphaX CRM Settings > AI Assist**
for the production upgrade path already flagged as a follow-up in the
existing setup script's own output message: a **named Cloudflare Tunnel**
(fixed address) locked down with **Cloudflare Access** service-auth, so
Cloudflare rejects any request at its edge — before it ever reaches the
tunnel — unless it carries a valid Service Token. Two new fields,
**CF-Access-Client-Id** and **CF-Access-Client-Secret**, are sent as request
headers on every call to the AI endpoint (`CF-Access-Client-Id` /
`CF-Access-Client-Secret`), stacking with the existing optional API-key
Authorization header rather than replacing it.

- New shared helper `alphax_crm.crm.utils.ai_request_headers()` builds these
  headers once; `api/ai.py`, `api/ai_query.py` and `api/ai_setup.py`'s
  connection tester all call it now instead of each building headers by
  hand, so the three call sites can no longer drift out of sync on auth.
- `AlphaX CRM Settings` gets a new collapsible "Secure Remote Access" section
  with step-by-step instructions (tunnel creation, DNS route, Access
  application + Service Token) and the two new credential fields.
- **Test AI Connection** now exercises these headers too (an unsaved Client
  Id can be tried before Save; the Client Secret, like the API key, is only
  ever read from the saved settings, since Password fields never reach the
  browser).

## [0.26.0] — 2026-09-29
### Changed — "Ask AI" moved from a floating button to toolbar buttons
Requested directly, after three straight releases fighting a floating
"Ask AI" circle that depended on `frappe.ready()` to know when it was safe
to touch the page — and `frappe.ready` turned out to simply not exist on
this site at all (0.25.4's finding). Rather than keep hardening a
self-injecting floating button against a boot sequence it can't reliably
observe, "Ask AI" now lives where every other AlphaX action already lives:
the list view's and form's own toolbar, using the exact same
`add_inner_button`/`add_custom_button` mechanism as "Log Follow-up",
"Import Logs" and "Executive Dashboard" already use successfully.
- This isn't just a workaround — it's a strictly better fit: a toolbar
  button only ever runs from a click, by which point the page is
  unquestionably loaded and `frappe`/jQuery/session are all available. There
  is no readiness race left to depend on, at all, on any site.
- **AlphaX PreLead**: "Ask AI" inner button on the list, next to Smart
  Import and Import Logs; "Ask AI" custom button on the form, in the
  AlphaX group.
- **Lead**: same — a new `lead_list.js` adds the list button (Lead is a
  core ERPNext doctype, so this goes through the `doctype_list_js` hook
  rather than the doctype-folder convention AlphaX PreLead's list uses),
  and the form button sits next to "Check Data Quality".
- **Opportunity**: "Ask AI" custom button added to the form toolbar.
- `alphax_ai_assistant.js` no longer self-injects anything on page load —
  it now just defines `window.alphax_open_ai_assistant(context)` plus two
  small helpers (`alphax_ai_form_context`, `alphax_ai_list_context`) that
  every doctype's own list/form script calls into, the same pattern already
  used for `window.alphax_log_followup`/`alphax_log_call` in `alphax_call.js`.
  All the dialog/table/chart logic itself is unchanged.

## [0.25.4] — 2026-09-29
### Fixed — `frappe.ready` doesn't exist at all on this site, not a timing race
0.25.3 assumed `frappe.ready` would show up eventually and polled for it for
20 seconds. Live evidence says otherwise: the console log showed 100+ retry
attempts, the full 20-second budget, and then "Gave up waiting for
frappe.ready" — while the rest of the desk (dialogs, forms, other buttons)
worked normally the entire time. `frappe.ready` isn't merely late on this
build, it's absent.
- Replaced the `frappe.ready` dependency with jQuery's own `$(fn)`
  DOM-ready, which this file already hard-depends on anyway (the button
  itself is built with `$(...)`). Once the DOM is ready, it polls briefly
  for `frappe.session.user` (written into the page inline as part of
  `frappe.boot`, so normally already present by then) before injecting the
  button — no dependency on any Frappe-specific readiness hook at all now.
- Verified with a simulation where `frappe.session` appears but
  `frappe.ready` never exists anywhere, matching the exact bug reported:
  the button now injects correctly.

## [0.25.3] — 2026-09-29
### Fixed — Ask AI button crash: `frappe.ready is not a function`
Root cause found from the browser console, using the diagnostic log added
in 0.25.2 — the very next line after "loaded" threw:
`Uncaught TypeError: frappe.ready is not a function`, at the top of the
script. On this site, `app_include_js` scripts can apparently execute
before Frappe's own core library has finished setting `frappe.ready` up —
so the very first line of real code in this script crashed immediately,
and the floating button was never injected. Not a deployment/caching
problem after all (that was a reasonable first guess, ruled out directly by
the console showing the "loaded" line every time).
- The script now waits for `frappe.ready` to actually exist (polling every
  100ms, up to ~20s) before using it, instead of assuming it's already
  there the instant this file runs. Verified with a standalone simulation:
  the button now injects correctly whether `frappe.ready` is available
  immediately or only appears later.
- If `frappe.ready` never shows up within ~20s (a genuinely broken page),
  it now logs `[AlphaX CRM] Gave up waiting for frappe.ready` instead of
  failing silently forever.

## [0.25.2] — 2026-09-29
### Investigating — global "Ask AI" button not appearing
Reported directly: the Executive Dashboard crash (fixed in 0.25.1, see
below — same report) was accompanied by "I am not finding the AI button
anywhere." The button's own code hasn't changed: `alphax_ai_assistant.js`
unconditionally injects a floating circular button on every desk page for
any logged-in user, via `app_include_js` (added in 0.23.0). Nothing in this
codebase gates it on a setting, a role, or Ollama being configured — it
should simply always be there. Given the 0.25.1 finding just above (a
version string that hadn't been current since 0.18.1 despite the code
itself being current), the most likely explanation is the same kind of gap
between "the file exists in the app" and "the browser actually received
it": a new entry in `app_include_js` needs the site's JS assets rebuilt
(`bench build`) and the browser cache cleared/hard-refreshed to pick it up
— dropping the file into the app's folder alone isn't enough.
- Added a console log at the very top of `ai_assistant.js`, outside every
  other check, so opening the browser console (F12) gives an immediate,
  unambiguous answer: if `[AlphaX CRM] ai_assistant.js loaded` is
  **missing**, the asset never reached the browser — a deploy/build/cache
  problem, not a bug in the script, and the fix is a fresh `bench build` +
  `bench migrate` + hard refresh (Ctrl/Cmd+Shift+R). If it's present but
  `[AlphaX CRM] Ask AI button injected` never follows, the console will now
  show the actual JavaScript error instead of a silent no-op.
- No functional change to the button or the AI Assistant itself — this is
  purely a diagnostic aid to find out which of the two situations it is.

## [0.25.1] — 2026-09-29
### Fixed — Executive Dashboard crash, and version-reporting mismatch
Both found from a real production error report (500 on opening the
Executive Dashboard) rather than testing in isolation.
- **`AttributeError: module 'frappe' has no attribute 'has_role'`** —
  `api/dashboard.py`'s `_require_management()` called a function that
  doesn't exist on the `frappe` module; role membership is checked with
  `frappe.get_roles()` (defaults to the current session user) instead. This
  broke the Executive Dashboard entirely for every user, including Sales
  Manager/System Manager, since the check ran (and crashed) before it could
  ever say yes.
- **App version reporting was stuck at 0.18.1** — every release since has
  bumped `VERSION` and `hooks.py`'s `app_version`, but never
  `alphax_crm/__init__.py`'s `__version__`, which is the value Frappe's own
  error pages and "App Versions" panel actually read. Purely a diagnostic
  accuracy fix — the installed code itself was current — but it's exactly
  why a traceback reported "0.18.1" long after 0.24.0's features (the
  dashboard itself) were already live. All three now move together.

## [0.25.0] — 2026-09-29
### Added — Smart Import: update existing records, content-aware column detection, multi-mobile combine
Requested directly: an "update existing" mode matched on company name, a
smarter Smart Import that understands column *content* (not just header
text) to name columns itself, and combining multiple mobile-number columns
instead of keeping only the first. All three run automatically on every
import — none of this is an opt-in step to remember, except "update
existing" itself, which is a deliberate choice per import (like "skip
duplicates") since it changes existing data rather than only adding to it.

- **Update existing records, matched by company name** — a new "Update
  existing records" checkbox in the import dialog. When a row's company
  name matches a record already in the system (company_name on
  Lead/PreLead, organization on Smart Lead), Smart Import fills in only the
  fields that record is currently missing — it never overwrites data
  that's already there. Matched rows get a new "Updated" status (own color
  in the result Excel, own count on the AlphaX Import Log, own line in the
  summary dialog), distinct from "Merged" (which is specifically for two
  rows of the *same import file* landing on the same contact).
- **Content-based column detection** — when a column's header text doesn't
  match anything Smart Import recognizes (wrong language, unexpected
  wording — "Cell #", "رقم١"), it now looks at a sample of the column's
  actual values: values that are unmistakably email addresses, phone
  numbers or website URLs get mapped automatically, at a 70% match
  threshold over at least 2 samples so a single odd value in an unrelated
  column can't hijack it. Deliberately narrow: company name and person name
  are NOT guessed from content — those value shapes are too easy to guess
  wrong, so they stay header/alias-based only. Wired into both the
  automatic import path and the "Correct Columns" dialog's pre-filled
  suggestions.
- **Multiple mobile-number columns combined, not first-wins** — a file with
  two (or three) mobile-labeled columns used to keep only the first
  non-blank value per row and silently drop the rest. Now every distinct
  number survives: the first goes to Mobile No as before, and any further
  distinct numbers spread into Phone / WhatsApp No (whichever of those the
  target doctype has and doesn't already have its own dedicated source
  column). The same number typed in two different formats in two columns is
  recognized as one number, not duplicated across two fields.
- Verified with a stubbed-Frappe test harness: content sniffing correctly
  guessing email/phone columns and correctly declining a below-threshold
  column; three-way mobile/phone/whatsapp distribution with dedup; and the
  update-existing path filling only blank fields, never touching populated
  ones, across both the `company_name` and `organization` company-field
  spellings.

## [0.24.0] — 2026-09-29
### Added — four analytic reports and an Executive Dashboard
Requested directly: analytic reports with required filters, plus a
management-quality dashboard, aimed at the bar set by Salesforce/Zoho. The
app already had operational reports (follow-ups due, idle/activity
monitoring, stage-transition day-gaps); this adds the management-analytics
layer on top: pipeline value, source ROI, win/loss, and a leaderboard, all
restricted to Sales Manager / System Manager.

**New Script Reports** (all require a From/To date range filter):
- **AlphaX Sales Pipeline & Forecast** — open Opportunity value by sales
  stage, plus a probability-weighted forecast, filterable by territory/owner.
- **AlphaX Lead Source Performance** — PreLead capture and conversion, and
  Lead win rate, per source — two funnel halves shown separately since a
  source that captures well but converts poorly is a different problem from
  one that converts well but barely captures anything.
- **AlphaX Win/Loss Analysis** — won vs lost deals and win rate, grouped by
  month, territory or owner.
- **AlphaX Sales Leaderboard** — per salesperson: deals won and value in the
  selected period, win rate, average deal size, an approximate average
  sales-cycle length, alongside their CURRENT open pipeline (a live
  snapshot, deliberately not bounded by the same date filter, since "what
  did you close" and "what are you carrying right now" are both real
  questions a manager asks).
- None of these hardcode which Opportunity status means "won" or "lost" —
  both are read from two new AlphaX CRM Settings fields (Sales Analytics
  section: `won_status`/`lost_status`, defaulting to "Converted"/"Lost")
  since that vocabulary is configured per install, not fixed. The AI
  Assistant's conversion-funnel question (v0.23.0) was quietly relying on a
  hardcoded "Closed Won" that likely never matched anything on this site —
  fixed to read the same setting.
- Lead Source Performance goes further: it treats whichever Lead Stage(s)
  in the existing Lead Stage Automation mapping contain the word "won" as
  the win signal, rather than assuming the installed default's exact
  wording — verified directly with a customized mapping in a test harness.

**New: AlphaX Executive Dashboard** (`Page`, route
`alphax-executive-dashboard`, linked from the PreLead list's AlphaX menu for
Sales Manager/System Manager) — one screen: 9 KPI tiles (new PreLeads/Leads,
conversion rate, deals won, won value, win rate, open pipeline, average
cycle days, overdue follow-ups), open pipeline by stage, top lead sources,
a 6-month trend (new PreLeads vs deals won), and a top-5 leaderboard.
Built as a custom Desk Page with its own styling (gradient KPI tiles, a red
variant when follow-ups are overdue) rather than assembled from stock
Number Card/Dashboard Chart widgets, so it reads as a distinct product
surface rather than a generic Frappe dashboard — charts use Frappe's own
bundled charting library, no external script loaded.

New files: `alphax_crm/api/dashboard.py`,
`alphax_crm/alphax_crm/page/alphax_executive_dashboard/`, four new
`alphax_crm/alphax_crm/report/…` folders. Settings gained a "Sales
Analytics" section (`won_status`, `lost_status`,
`dashboard_default_range_days`).

## [0.23.0] — 2026-09-29
### Added — global AI Assistant: ask anything, anywhere, with tables and charts
Requested directly after confirming the AI connection worked: more AI
support at every screen, plus a global query box, with reports and
graphical output. Added a floating "Ask AI" button available on every desk
page (form, list, report — anywhere), backed by the same local AI server
already configured in Settings.
- New `alphax_crm/api/ai_query.py`. A question is never turned into raw SQL
  or handed to the model to run freely — the model only ever picks a
  *capability name* plus a few parameters from a small, explicit allow-list
  (doctype by doctype, field by field, declared in `ALLOWED`), and every
  parameter it returns is re-validated against that allow-list in Python
  before it touches a query. An invented or injected fieldname is dropped,
  not executed — verified directly (disallowed doctype, disallowed
  group-by field, and a non-scalar filter value are all rejected before
  reaching any query).
- Every query runs through `frappe.get_list` with the ASKING USER'S OWN
  permissions (never `ignore_permissions`) — the assistant is a faster way
  to ask, not a way around a Sales User only seeing their own records.
- Six built-in capabilities covering the questions this kind of CRM gets
  asked most: `aggregate` (count/sum/avg any allow-listed field, grouped —
  "how many leads by source this month"), `list_records` (a filtered list),
  `pipeline_value` (Opportunity amount by stage/status/territory),
  `conversion_funnel` (PreLead → converted → Opportunity → Won),
  `overdue_followups` (from the existing AlphaX Follow-up doctype), and
  `stage_durations` (from the existing Lead Stage Automation day-gap
  tracking — so a question like "which stage transition is slowest" now has
  a direct answer instead of only a script report).
- A question that isn't about CRM data at all (a how-to, a definition) gets
  a plain conversational answer instead of a forced, wrong query.
- The final sentence the user reads is written by a *second* model call
  that is only shown the actual queried rows — it cannot invent a number
  that isn't in that result set.
- Answers can include a data table (first 20 rows shown) and, where it
  makes sense, a bar chart rendered with Frappe's own bundled charting
  library (no external script loaded).
- The assistant knows what you're looking at: opened from a Lead/
  Opportunity/PreLead form or a list view, the current record/list is sent
  as context so "summarize this" or a follow-up question doesn't need you
  to repeat which record you mean.
- New file: `public/js/alphax_ai_assistant.js`, added to `app_include_js`
  so it loads on every desk page. Reuses the existing `ai_enabled`/
  `ai_base_url`/etc. settings — no separate on/off switch to configure.

## [0.22.3] — 2026-09-28
### Fixed — cloudflared install failed on a freshly-opened PowerShell window
Reported directly from a live run: Ollama installed and the model pulled
fine (`llama3.1:8b`, 4.9GB, verified), then it failed at
`Start-Process -FilePath "cloudflared" ...` with "The system cannot find
the file specified."
- Root cause: `winget install ... Cloudflare.cloudflared` updates the
  Machine/User PATH in the registry, but the PowerShell process already
  running (the one executing this very script) keeps the PATH it started
  with — it has no way to see that update until a *new* window is opened.
  So the very next line, still in the same process, couldn't find
  `cloudflared` even though winget had just reported success.
- Fixed by downloading `cloudflared.exe` directly to the same config folder
  the script already uses (`C:\AlphaX\AI\cloudflared.exe`) instead of going
  through winget, and always invoking it by that full path — no PATH
  dependency at all. Also refreshed `$env:Path` right after an Ollama
  install for the same reason, protecting the equivalent first-run case
  (Ollama not previously installed) that this test run happened not to hit.
- `alphax_crm/api/ai_setup.py`: Windows script only — macOS/Linux install
  cloudflared to locations already on PATH by default (Homebrew's bin dir,
  `/usr/local/bin`) so they were not affected.

## [0.22.2] — 2026-09-28
### Added — setup script checks RAM/disk before installing anything
Requested directly: check whether the target machine can actually handle
the chosen model size before running the install. Each setup script (all
three OSes) now starts with a resource check, not the AlphaX CRM Settings
GUI — the browser downloading the script is often an admin's own laptop,
not the machine the script will actually run on, so the check has to happen
on the real target to mean anything.
- Reads actual total RAM and free disk space on the machine (Windows:
  `Get-CimInstance Win32_ComputerSystem` / `Get-PSDrive`; macOS: `sysctl
  hw.memsize` / `df`; Linux: `/proc/meminfo` / `df`) and compares against
  conservative minimums per model (`AlphaX CRM Settings` GUI dropdown now
  shows them too): Small (llama3.2:3b) wants 8GB RAM / 5GB disk, Medium
  (llama3.1:8b) wants 16GB RAM / 10GB disk.
- If the machine falls short, prints exactly which resource is short and by
  how much, and asks for an explicit "type YES to continue" before doing
  anything further — machines that meet spec (the common case) sail through
  with no prompt at all, so this doesn't reintroduce the "stuck waiting for
  input" problem v0.22.1 just removed.
- `alphax_crm/api/ai_setup.py`: `MODEL_SIZES` now carries `min_ram_gb`/
  `min_disk_gb` alongside each model tag, substituted into the generated
  script the same way the model itself already was.

## [0.22.1] — 2026-09-28
### Changed — Ollama setup script is now a double-click, not a terminal session
Feedback from actually running v0.22.0's script live: PowerShell's own
copy/paste handling reversed multi-line pastes and the interactive "Enter 1
or 2" model prompt was an easy place to get stuck (running the raw text
instead of the file, forgetting the execution-policy flag, etc.). Moved
everything that used to be a terminal interaction into the AlphaX CRM
Settings GUI instead:
- **Download AI Server Setup Script** now opens a small dialog asking for
  model size (Small/Medium) *before* the file downloads — the choice is
  baked directly into the generated script, so the machine that runs it is
  never asked anything.
- **Windows**: the download is now a single `.bat` file. Double-click it —
  no PowerShell window to open, no execution-policy command to type. (The
  PowerShell logic is embedded as a base64 `-EncodedCommand`, so there's
  still just one file and no quoting issues from the script's own braces.)
- **macOS**: the download is now a `.command` file, which double-clicks to
  open Terminal and run itself (right-click → Open the first time, since
  macOS blocks unsigned downloaded scripts on a plain double-click).
- **Linux** stays a terminal `bash file.sh` run — no universal double-click
  convention across desktop environments — but the model prompt is gone
  there too.
- `alphax_crm/api/ai_setup.py`: `download_setup_script` now takes
  `model_size` ("small"/"medium"); Windows path returns the `.bat` wrapper.

## [0.22.0] — 2026-09-28
### Added — Smart Import now keeps a permanent, downloadable result log
Every Smart Import run (sync or background) now creates an **AlphaX Import
Log** record and attaches a result Excel to it: the original file's own
columns, in the original row order, plus two new columns — **Import
Status** (Imported / Merged / Skipped / Failed) and **Error Message** — with
each row shaded green/yellow/red for quick scanning. A failed row can be
fixed directly in that downloaded file and re-uploaded.
- New doctypes: `AlphaX Import Log` (one per run — counts, source file name,
  who ran it, the attached result Excel) and its child table `AlphaX Import
  Log Row` (per-row status/reference/message, browsable in the desk without
  opening the Excel).
- The Smart Import result dialog now includes a "Download Result Excel"
  link, and the PreLead list view has a new "Import Logs" button that opens
  the full history (`alphax_crm/api/lead_import.py`, `alphax_prelead_list.js`).
- Log creation never blocks or fails an import — a problem building the log
  is caught and written to the Error Log doctype, not surfaced to the user,
  since the rows have already been committed by that point.

### Added — one-click setup for a shared local AI (Ollama) server
AlphaX CRM Settings already had an "AI Assist" section that talks to a
self-hosted, Ollama-compatible endpoint so no lead data reaches a
third-party AI vendor — what was missing was the setup step. Note on scope:
a web page cannot reach into an arbitrary PC and install software on it —
that's a deliberate browser/OS security boundary, not a gap here. What it
*can* do is generate a complete, ready-to-run setup script for the one
machine chosen to act as the office's shared AI server.
- New "AI Assist" buttons in AlphaX CRM Settings: **Download AI Server Setup
  Script** (Windows / macOS / Linux) and **Test AI Connection**.
- Each generated script installs Ollama if missing, lets the person choose a
  model size interactively (small/3B or medium/8B), configures Ollama to
  listen on all interfaces, installs `cloudflared` and opens a secure quick
  tunnel (no Cloudflare account needed) so this Frappe Cloud site can reach
  a machine sitting behind an office router/firewall, and finally calls back
  to the new `alphax_crm.api.ai_setup.register_endpoint` (guest-accessible,
  gated by a per-site random token embedded only in that script) to fill in
  **AI Base URL** and **Model** on the Settings form automatically — no
  copy/paste step left. A "Revoke Old Scripts" button rotates the token,
  invalidating every previously downloaded script.
- **Test AI Connection** runs from the server (the same side that actually
  calls the AI endpoint in real use) against whatever's currently in the
  form, even unsaved, and reports back the model's reply or the exact
  connection error.
- New files: `alphax_crm/api/ai_setup.py`, `public/js/crm_settings.js`.
  New Settings field: `ai_setup_token` (hidden, auto-generated).
- Scope note left for a deliberate follow-up, not bundled here: the quick
  tunnel's URL changes if the tunnel process restarts — fine to get running
  today, but a permanent setup uses a named Cloudflare Tunnel (needs a free
  Cloudflare account) for a fixed URL.

## [0.21.1] — 2026-09-27
### Fixed — one bad row cascaded into dozens of confusing, identical failures
Reported directly from a real Smart Import run: 39 rows all failed with an
error naming the exact same record, `[AlphaX PreLead, PLD-2026-00160]:
prospect_name`, as if all 39 rows had somehow collided with one existing
document. None of them had — none of the 39 were ever created.
- Root cause: on a failed row, `_execute()` rolls back to a per-row
  savepoint (`frappe.db.rollback(save_point=...)`), and that rollback also
  undoes the naming-series counter's increment for `naming_series:`-autonamed
  doctypes (AlphaX PreLead's own naming). The *next* row then gets handed
  the exact same next-available name the failed row never actually got to
  keep — so if the underlying problem (e.g. a required field the row
  genuinely can't supply) repeats across a run of rows, every one of them
  fails under that same reused name, and the failure list reads like one
  record breaking 39 times instead of 39 different rows each missing the
  same thing.
- Fixed by checking required fields **before** ever calling
  `doc.insert()`: a row missing a required field now fails immediately with
  a plain-language reason (`"Missing required field(s): PreLead / Contact
  Name"`) and never touches the naming series at all, so there's nothing
  for the next row to collide with.
- Extended the "correct it so it imports" fallback (v0.20.0 added
  prospect_name ← company_name) one step further: if a row has *no* company
  name either, prospect_name now also falls back to the row's email or
  phone number before giving up — a row with a real contact method is
  still a usable lead even with no name attached to it. Only a row with
  none of company name, email, mobile or phone is ever reported as missing
  the field, and only that row.
- Verified with a stubbed-metadata harness: a row missing an unfillable
  required field fails once with a specific, correct reason and inserts
  nothing; a row with only an email/phone still successfully imports using
  that as the name; a completely empty row is silently skipped rather than
  reported as a confusing failure.

## [0.21.0] — 2026-09-27
### Added — the manual fixes from the last two Excel corrections, built into Smart Import itself
Prompted by having to hand-correct two of the customer's real files (a blank
"Agent" column header, two columns both literally named "Comments", and
duplicate companies split across two rows with complementary data) before
they were importable — the request was to put that same correction logic
into the app so it happens automatically, not by hand each time.
- **No column can silently overwrite another one anymore.** `_read_rows`
  now runs every header through `_dedupe_headers()`: a blank header becomes
  "Column N" (its position), and a repeated header becomes "Comments (2)",
  "Comments (3)", etc., before it's ever used as a dict key. Previously
  `{header: value for header, value in zip(headers, row)}` meant a second
  column named "Comments" silently clobbered the first on every row — this
  was a real, generic data-loss bug, not specific to one file. `scan_file`
  now returns `header_notices` describing exactly what was renamed, shown
  as a warning in the Smart Import confirmation dialog, with a pointer to
  Correct Columns to point the renamed column at the right field.
- **Duplicate rows within the same file are merged, not just skipped.**
  Two rows for the same contact — matching on email, mobile, *or* landline
  phone (whichever they share; previously only email/mobile were checked at
  all, so two rows sharing just a landline weren't caught) — used to insert
  the first and silently skip the second, dropping whatever unique data the
  second row had. Now the second row's non-blank fields are merged into the
  first row's newly-inserted record instead, and the result summary reports
  a new `merged` list (row → the record it was folded into) alongside
  `inserted`/`skipped`/`failed`. A match against a record that already
  existed *before* this import still just skips, unchanged — merging into
  older, unrelated data during a bulk import is a bigger decision than
  merging two rows of the same file a human clearly meant as one entry.
- Verified with a stubbed-metadata harness: blank/duplicate/whitespace
  headers all get distinct, non-colliding keys; two rows sharing only a
  phone number (one has email, the other doesn't) merge into a single
  record with both fields populated and the required-name fallback still
  applied; a genuinely unrelated row still inserts normally.

## [0.20.0] — 2026-09-27
### Fixed — Smart Import couldn't recognize (or let you correct) non-English headers
Root cause: `_normalize_header()`, the function every alias/label match runs
through, stripped anything outside `[a-z0-9]` — which is *all* of an Arabic
(or any non-Latin) header. Every Arabic column in a file normalized to the
same empty string and collided with every other one, so auto-detection
could never reliably match a non-English export, and there was no fallback
in the app to say "this column is actually Company Name" — it would just
come back as an ignored column with nothing you could do about it short of
editing the file outside the app. Confirmed against the customer's own
Arabic commercial-registry export (26 columns, none in English except
"Status"/"Comments"/"Agent"/"DATE").
- `_normalize_header()` now uses a Unicode-aware `\w` match instead of
  `[a-z0-9]`, so Arabic (and any other script) normalizes to a distinct key
  per header instead of colliding into `""`.
- Added Arabic aliases for the fields most export sheets actually carry
  (company/establishment name, phone, mobile, email, website, city) to
  `FIELD_ALIASES`, so a similarly-shaped Arabic export auto-maps out of the
  box going forward.
- **New: "Correct Columns…" step**, right in the Smart Import confirmation
  dialog. Opens a dialog listing every column in the file with a dropdown
  of every field on the chosen target doctype (required fields marked `*`),
  pre-filled with AlphaX's best guess (or your last correction), plus a
  sample value from the file so you can tell what a column actually holds.
  Fix a wrong guess or map a column nothing auto-detects, click "Apply &
  Re-check", and the confirmation dialog re-scans against your corrected
  mapping — missing-master-data detection and the "N rows found" summary
  all update to match. This is the option that was missing: previously
  "Mapped fields" / "Ignored columns" were read-only text with no way to
  fix either.
- `AlphaX PreLead`'s required "PreLead / Contact Name" is now backfilled
  from Company Name when a file has no individual contact name at all — a
  B2B registry/company-list export never will, and failing all 2,000+ rows
  on a required field the source data structurally can't supply helps no
  one.
- Backend: `scan_file` and `run_import` both take an optional `column_map`
  (header → fieldname, `""` = skip, `__full_name__` = split into
  First/Last at import time) that overrides auto-detection entirely for
  that run; `scan_file` also always returns `raw_headers`,
  `column_suggestions`, `column_samples` and `importable_fields` so
  "Correct Columns" can be opened even on a file that auto-mapped
  perfectly, not only when something was left unmapped.
- Verified with a stubbed-metadata harness against the real Arabic file's
  actual header row: correct per-header suggestions, explicit
  column-map application (including the skip + full-name-split paths and
  phone normalization), and the prospect_name-from-company_name fallback.

## [0.19.0] — 2026-09-20
### Added — first pass at "AI-automation of the human gaps"
Three concrete, requested pieces of the wider automation ask. Nothing
here is AI/ML-based yet (no model calls); it's config-driven automation
that removes three specific places a human step was assumed but nothing
enforced it. `alphax_crm/api/ai.py` (lead classification/reply drafting)
is unrelated existing functionality and untouched.

- **Auto-set Lead Stage from Lead Status.** Confirmed against the real
  production Lead: **"Lead Status"** (label) is the customer's own
  Customize Form field `custom_lead_status` (Lead / Prospect / Cold Lead
  / Inactive Lead / Successful / Customer) — a coarse, human-picked
  bucket. **"Lead Stage"** (label) is actually the *native* `status`
  field (Qualified lead / Quotation / Postponed / Lost with reason /
  Contract Under Signing / Won / ...) — the field ERPNext's own pipeline
  logic, kanban and the Data Quality Gate all key off. The two had no
  link between them, so Lead Stage could silently drift out of step with
  what the salesperson actually picked as Lead Status.
  Now, whenever Lead Status changes, Lead Stage is set automatically
  from a configurable mapping table (**AlphaX CRM Settings → Lead Stage
  Automation → Lead Status → Lead Stage Mapping**, doctype `AlphaX Lead
  Stage Map`), seeded on install/migrate with the exact mapping
  confirmed with the customer:
  | Lead Status | Lead Stage |
  |---|---|
  | Lead | Qualified lead |
  | Prospect | Quotation |
  | Cold Lead | Postponed |
  | Inactive Lead | Lost with reason |
  | Successful | Contract Under Signing |
  | Customer | Won |
  Seeding only ever fills the table if it's empty, so a customized
  mapping is never overwritten on a later migrate. A toggle (**"Auto-set
  Lead Stage from Lead Status"**, default on) can turn the whole thing
  off; a Lead Status with no configured mapping row is left alone rather
  than guessed at. Implemented in `crm/lead.py::_sync_stage_from_status`,
  wired into the existing `validate()` hook (after the Data Quality Gate,
  so a blocked save never logs a stage change that didn't actually
  happen). Defensive throughout: does nothing if either field doesn't
  exist on a given site (`meta.has_field` checks), consistent with the
  project's running rule of never assuming a field name from ERPNext
  defaults.
- **"Day gap between actions" tracking.** New doctype `AlphaX Stage
  Transition Log` records every Lead Status, Lead Stage and approval
  Workflow State change on Lead / AlphaX PreLead / Opportunity, each row
  carrying `days_since_previous` — the elapsed time since *that same
  record* last changed *that same field* — computed automatically at
  the moment of the next change (`crm/activity.py::record_transition`),
  no separate cron pass needed to backfill it. New report **"AlphaX
  Stage Duration Report"** aggregates the log into avg/min/max day-gap
  per (record type, tracked field, from-value, to-value), sorted slowest
  first, so a stalled step in the pipeline (e.g. "Pending Approval →
  Approved averaging 9.4 days") is visible as a number instead of
  something someone eventually notices by hand. Gated by a new setting,
  **"Track day-gap between stage changes"** (`track_stage_durations`,
  default on).
- **Schedule monitoring.** New daily scheduled job
  `crm.tasks.notify_overdue_schedules` checks every record's latest
  Log Follow-up "Next Follow-up Date" (the same field the existing
  "AlphaX Follow-ups Due" report already reads) and sends each agent
  with overdue items a single grouped Notification Log entry (not one
  per record) listing what's overdue and by how many days. Gated by a
  new setting, **"Notify agents of overdue schedules"**
  (`schedule_reminders_enabled`, default on). This sits alongside the
  existing "AlphaX Follow-ups Due" report and the stale-record scan
  rather than replacing either — the report is pull (someone opens it),
  the stale scan watches idle *records*, this watches missed *promised
  dates* and pushes a nudge.
- Verified with a stubbed-`frappe` harness covering: a brand-new Lead
  created with a Lead Status already set; an existing Lead's Lead Status
  changing (mapping applied, day-gap logged); an unrelated save where
  Lead Status did not change (must NOT re-fire or log again); a Lead
  Status value with no configured mapping row (Lead Stage left
  untouched, nothing guessed); and a second transition a simulated day
  later (day-gap correctly computed as 1.0). All 5 scenarios pass.
- Refactored `_active_lead_workflow_field()` (previously private to
  `crm/prelead.py`) into a shared `crm.utils.active_lead_workflow_field()`
  since Lead's new workflow-transition logging needed the same "which
  workflow is actually active on this site" lookup; `prelead.py` keeps a
  thin back-compat wrapper so nothing else needed to change.
### Known gaps (flagged, not yet built)
- The newer 7-transition "Lead Approval -CRM" workflow JSON (with the
  two added Sales-Manager-only Approve shortcuts from Draft/Returned for
  Correction, and `allow_edit: "All"` on Returned/Approved) has not yet
  been reconciled into `setup_lead_approval_workflow()`, which still
  provisions the original 5-transition version.
- The broader "what else should AI check" question (near-duplicate/fuzzy
  matching beyond exact-field dedup, inbound-message triage, stalled-lead
  nudges informed by the new day-gap data) is advisory only so far — no
  code yet, pending confirmation of which of these to build next.

## [0.18.1] — 2026-09-14
### Fixed
- Lead's "Source PreLead" field (`alphax_prospect`) existed on-site but
  wasn't visible on the form — found via Customize Form that `Hidden` was
  checked. The field definition in `setup_custom_fields()` never
  explicitly listed `hidden` either way, so a generic sync only reliably
  touches properties it's explicitly given — it never had a reason to
  flip an existing `hidden: 1` back to `0`. Now sets `"hidden": 0`
  explicitly in the definition, and additionally forces it directly via
  `frappe.db.set_value` right after the sync runs, so this can't
  silently stay invisible again regardless of how the generic property
  sync behaves.

## [0.18.0] — 2026-09-14
### Fixed / Changed
- **The Data Quality Gate never actually fired on this site.** It gated
  on status moving *into* a hardcoded pair (`"Opportunity"`,
  `"Converted"`) — ERPNext's out-of-box status names — but this site's
  real Lead status list is entirely custom (Lead, Open, Replied,
  Opportunity, Quotation, Interested, Qualified lead, Proposal sent,
  Won, ...), so that condition never matched and the gate silently never
  triggered, regardless of completeness score. Matches exactly what the
  screenshot showed: a Lead at 60% completeness moved from "Lead" to
  "Interested" with no block at all.
### Added
- **New setting: "Gate When Leaving Status"** (`dq_gate_from_statuses`,
  comma-separated, default `"Lead"`). The gate now fires based on the
  status being **left**, not a hardcoded status being entered — so it
  works with any custom status list without code changes. Default
  behavior: nothing blocks while a Lead stays at "Lead", but moving it to
  *any other* status requires the configured required fields to be
  complete first. This is the "provision to define the value" asked for
  — the gated status is fully configurable, not hardcoded, including to
  more than one status at once (comma-separated).
- Verified against the exact reported scenario plus variations, using a
  stubbed `enforce()` run: (1) Lead → Interested at 60% completeness now
  correctly blocks, naming the missing field; (2) staying at "Lead"
  triggers nothing; (3) reconfiguring the gate to a different status
  (e.g. "Qualified lead") correctly moves where the check applies,
  confirming it's genuinely configurable and not just re-hardcoded to a
  different value.

## [0.17.2] — 2026-09-08
### Added
- **A converted PreLead is now read-only, enforced both client- and
  server-side.** Previously a PreLead stayed fully editable after
  converting to a Lead — including its Status, which could trigger
  another (nonsensical) conversion attempt or automation on a record
  that's already done its job.
  - **Client-side**: `frm.disable_form()` locks the whole form once
    `converted` is set, with a blue banner naming the Lead. The
    "Log Follow-up" and "Log a Call" actions are hidden too (further
    activity belongs on the Lead now); "Follow-up History", "Call
    History", and "Open Lead" remain available since they're read-only
    or navigate away.
  - **Server-side**: `validate()` now throws if a PreLead was already
    converted before this save, so the lock can't be bypassed via API
    calls, scripts, or bulk edit — only the UI enforcing it wouldn't be
    enough. Verified all three cases with a stubbed `validate()` run: a
    brand-new record is unaffected, the save that performs the actual
    not-yet-converted → converted transition is correctly still allowed
    (this check would otherwise block itself), and a second edit attempt
    on an already-converted record is correctly blocked with a clear
    message naming the Lead.
  - Confirmed no internal automation could be broken by this: every
    place that mutates a PreLead after creation (status revert,
    conversion-failure flag, clearing that flag) already uses direct
    `frappe.db.set_value`/`db_set`, never a full `.save()` — so none of
    it passes through the new `validate()` guard at all.

## [0.17.1] — 2026-09-08
### Changed
- **Both cross-reference fields between PreLead and Lead changed from Link
  to Data**, to let either record be deleted independently: PreLead's
  `Created Lead` and Lead's `Source PreLead`. Only converting one side
  (the one visible on the PreLead form) would have solved deleting the
  Lead but not the PreLead — Frappe blocks deleting a document if *any*
  Link field anywhere points at it, so the PreLead's own Link was what
  blocked deleting the Lead, and Lead's *reverse* Link
  (`alphax_prospect`/"Source PreLead") was what blocked deleting the
  PreLead. Both needed to change for both directions to actually work.
- No data migration involved: Link and Data fields are both stored as
  plain text in Frappe, so existing values on both sides remain valid
  as-is — this only removes the referential-integrity check, it doesn't
  touch how the values are stored.
- Deliberately no cascade logic added: deleting either side leaves the
  other completely untouched, including its status — there's nothing to
  "keep in sync" because nothing here writes to the other document at
  all anymore. If a Lead is deleted after conversion, the PreLead's
  "Created Lead" text simply names a record that no longer exists;
  nothing auto-clears it.

## [0.17.0] — 2026-09-01
### Added
- Two new fields on AlphaX PreLead, in the previously-empty gap in the
  identity section (right column, below Status):
  - **Created By** (`owner`, read-only, Link → User) — Frappe's own
    built-in record-creator tracking, exposed on the form. Deliberately
    distinct from the existing **PreLead Owner (Sales Person)** field:
    Owner can be reassigned later (via Assigned To or a bulk edit); this
    can't, since it's who actually created the record.
  - **Company Website** (`website`, Data).
- Wired `website` through both conversion paths in `crm/prelead.py`
  (direct to Lead, and via Smart Lead — Lead and Smart Lead both already
  have their own `website` field) so it isn't a dead-end form field.
  Also: Smart Import's column-alias table already had a `website` entry
  (LinkedIn Profile / linkedin / website url) from 0.10.3 that silently
  did nothing for Prospect/PreLead imports because the field didn't
  exist — it now activates automatically, no code change needed there.

## [0.16.1] — 2026-09-01
### Changed
- **PreLead Owner (Sales Person)** is now read-only on the form. It's
  still set automatically to the creator on a new PreLead (that happens
  in server-side code, which `read_only` doesn't block — only manual
  editing through the form UI is disabled). To reassign, use the
  Assigned To sidebar or a bulk edit.

## [0.16.0] — 2026-09-01
### Removed
- **Territory** field removed from AlphaX PreLead (native field, not one of
  the dynamically-injected accounting-dimension fields). Also removed the
  now-dead territory-copy code in both conversion paths in `crm/prelead.py`
  — harmless to leave (the field just always reads empty) but pointless to
  keep. Lead's own Territory field is untouched; this only affects PreLead.

### Added
- **PreLead can now belong to multiple cost centers.** Previously Cost
  Center on PreLead (when the opt-in Accounting Dimensions feature is
  enabled) was a single flat Link — no way to represent one PreLead
  spanning more than one cost center. Rather than invent a new mechanism,
  reused the exact pattern AlphaX Smart Lead already has for this same
  problem: when "cost_center" is in the enabled dimension fields, PreLead
  now gets a **Cost Center Splits** table (Business Line + Cost Center +
  split %) instead of a single dropdown — the same `AlphaX Service
  Dimension` child doctype Smart Lead already uses, not a second one.
  Other dimension fields (Department, Business Division, Employee Cost
  Center) are unaffected and remain flat Links, since only Cost Center was
  flagged as needing this.
  On conversion to Lead (both the direct path and via Smart Lead), the
  splits resolve to a single "primary" cost center — highest split % wins
  — using the identical resolution Smart Lead already uses for its own
  splits. Going via Smart Lead, the PreLead's splits are carried into the
  new Smart Lead's own `service_dimensions` table first, so Smart Lead's
  existing sync-to-Lead logic picks it up with no special-casing needed
  there at all.
  Verified in isolation: the split-resolution logic (highest % wins, empty
  and None cases) and the field-injection special-casing (`cost_center` →
  Table, other dimension fields → unaffected Links, `insert_after` chain
  intact) both behave as designed.

## [0.15.1] — 2026-09-01
### Changed — supersedes 0.15.0's rename, before it was ever deployed
- 0.15.0 renamed `AlphaX Prospect` \u2192 `AlphaX Lead Entry Point`, but
  that version was never actually deployed to the live site (confirmed
  from a screenshot still showing the original `AlphaX Prospect` label).
  Renamed again, this time to the final name: **`AlphaX PreLead`** /
  **`AlphaX PreLead Status`**. Same full scope as 0.15.0's rename
  (doctype folders, JSON `name`, controller classes now `AlphaXPreLead` /
  `AlphaXPreLeadStatus`, the business-logic module now `crm/prelead.py`,
  the form script now `public/js/prelead.js`, the list-view script and
  filename, every `hooks.py` registration, `DIM_TARGETS`/dimension
  anchors, the Lead-side Link field's target and label, and every
  workspace/report/settings label and description) \u2014 plus two
  additional stale references caught this time that the 0.15.0 pass had
  left behind: the list view's bulk-convert call still pointed at the old
  `crm.lead_entry_point` module path, and a docstring in
  `api/lead_import.py` still named the old list-view filename. Naming
  series is now `PLD-.YYYY.-`.
- Since 0.15.0 was never live, the deployment path is simpler than what
  0.15.0's own notes described: rename directly from `AlphaX Prospect` to
  `AlphaX PreLead` on the site (see Deployment note below) \u2014 no
  intermediate `AlphaX Lead Entry Point` state to pass through.
- Also corrected my own earlier framing: 0.15.0's changelog said
  historical `patches/*` files were left untouched to preserve history.
  That's true for descriptive comments/docstrings, but
  `patches/v0_6/add_dimensions_and_backfill.py` passes a doctype name as
  a literal function argument (`backfill_activity_monitor([...,
  "AlphaX Prospect"])`) \u2014 since Frappe replays all historical patches
  in sequence on a brand-new install, that argument has to match the
  *current* doctype name to actually work, so it was updated both times
  (correctly, if not for the reason originally stated).
- Full-tree verification repeated: `py_compile`, JSON/JS syntax, a
  repo-wide grep confirming zero references to either old name
  (`AlphaX Prospect` or `AlphaX Lead Entry Point`) remain, folder/JSON
  `name`/controller-class agreement for both doctypes, and that
  `hooks.py`'s function references match what's actually defined in
  `crm/prelead.py`.

### Deployment note
Same as 0.15.0's, updated for the final name. An app update alone doesn't
touch existing `AlphaX Prospect` records or the underlying table. To
rename the live doctype after deploying this version:

**Via Desk UI:** DocType list \u2192 open **AlphaX Prospect** \u2192
**\u22ef menu \u2192 Rename** \u2192 `AlphaX PreLead`. Repeat for
**AlphaX Prospect Status** \u2192 `AlphaX PreLead Status`.

**Via bench:**
```
bench --site <site> execute frappe.rename_doc --args "['DocType','AlphaX Prospect','AlphaX PreLead']"
bench --site <site> execute frappe.rename_doc --args "['DocType','AlphaX Prospect Status','AlphaX PreLead Status']"
```

Take a backup first and rehearse on staging if possible \u2014 same
caveats as 0.15.0. Existing records keep their old `PROS-...` names;
only new records use the `PLD-...` series.

## [0.15.0] — 2026-08-24
### Changed — BREAKING: doctype rename, requires a manual site-side step
- **Renamed `AlphaX Prospect` \u2192 `AlphaX Lead Entry Point`**, and
  **`AlphaX Prospect Status` \u2192 `AlphaX Lead Entry Point Status`**,
  to resolve a real naming collision: ERPNext ships its own native
  `Prospect` doctype (aggregates Leads/Opportunities under a company
  account, via a `Prospect Lead` child table) which is a *different*
  concept sitting *after* Lead in ERPNext's real funnel \u2014 while ours
  sits *before* Lead as the pre-qualification calling list. Confirmed via
  ERPNext's own source before renaming. The funnel is now:
  **Lead Entry Point \u2192 Lead \u2192 (ERPNext's native) Prospect \u2192
  Opportunity**, which rides on ERPNext's real pipeline instead of
  shadowing it with a lookalike name.
- Scope of the rename: doctype folders, JSON `name`, controller classes
  (`AlphaXLeadEntryPoint`, `AlphaXLeadEntryPointStatus`), the business-logic
  module (`crm/prospect.py` \u2192 `crm/lead_entry_point.py`), the form
  script (`public/js/prospect.js` \u2192 `public/js/lead_entry_point.js`),
  the list-view script and its filename, every `hooks.py` registration
  (`doctype_js`, `doc_events`), `DIM_TARGETS`/`DIM_ANCHOR`, the Lead-side
  Link field's target doctype and label, all workspace/report/settings
  labels and descriptions, and the naming series (`PROS-.YYYY.-` \u2192
  `LEP-.YYYY.-`, new records only).
- Deliberately **not** renamed: internal fieldnames (`prospect_name`,
  `prospect_owner`, the Settings fields `prospect_autoconvert` etc.,
  Lead's `alphax_prospect` link fieldname) and historical `patches/*`
  files. Fieldnames are live database columns with real data in them on
  every existing record \u2014 renaming those needs `frappe.rename_field`
  data migration, which is a separate, bigger decision than a display-name
  rename and wasn't part of what was asked. Old patch files are a record
  of what actually ran historically and rewriting them after the fact
  would misrepresent that history.
- **Found and fixed, opportunistically, a genuinely pre-existing bug**
  encountered while working in the list-view file: the "Convert to Lead"
  bulk action called `alphax_crm.api.prospect.convert_to_lead`, a method
  that has never existed in this app (no `api/prospect.py` ever existed;
  the real logic was always a private, unexposed `_convert_to_lead`). That
  button has silently done nothing since before this session started. Added
  a proper whitelisted `bulk_convert_to_lead()` wrapping the same
  conversion logic the automatic status-driven path uses, and pointed the
  list view at it.
- Full-tree verification: `py_compile` across every `.py` file, JSON/JS
  syntax checks, a repo-wide grep confirming zero remaining references to
  the old doctype names anywhere, and an explicit check that folder name /
  JSON `name` / controller class agree for both renamed doctypes (the
  exact mismatch class that caused the AlphaX Business Unit install
  failure earlier in this app's history).

### Deployment note
Existing `AlphaX Prospect` / `AlphaX Prospect Status` records are **not**
touched by installing this app version \u2014 an app update alone only
changes code, not existing document names or the underlying database
table. To actually rename the live doctype (its table, and every Link
field pointing at it) on a site that already has data, run this **after**
deploying this app version, not before (the renamed controller files need
to already be in place):

**Easiest \u2014 via Desk UI** (recommended if you're not comfortable with
bench console): go to the DocType list, open **AlphaX Prospect**, use the
**\u22ef menu \u2192 Rename**, and rename it to `AlphaX Lead Entry Point`.
Repeat for **AlphaX Prospect Status** \u2192 `AlphaX Lead Entry Point Status`.

**Or via bench**, if you prefer the command line:
```
bench --site <site> execute frappe.rename_doc --args "['DocType','AlphaX Prospect','AlphaX Lead Entry Point']"
bench --site <site> execute frappe.rename_doc --args "['DocType','AlphaX Prospect Status','AlphaX Lead Entry Point Status']"
```
(There's no `bench rename-doctype` command \u2014 `frappe.rename_doc` is
the actual mechanism; both paths call the same thing under the hood.)

Either way: **take a site backup first**, and ideally rehearse this on a
staging copy before touching production \u2014 renaming a DocType with
existing data is a well-known rough edge in Frappe (it also tries to
rename controller files on disk, which is exactly why deploying this
app version *first* matters, so it finds the renamed files already
correct rather than clashing with them). Existing records keep their old
`PROS-...` names regardless \u2014 the naming series change only affects
newly created records going forward.

## [0.14.1] — 2026-08-24
### Changed
- Renamed the doctype introduced in 0.14.0 from **AlphaX Lead Intake** to
  **AlphaX Lead Initiation** (folder, JSON `name`, controller class
  `AlphaXLeadInitiation`, naming series `INIT-.YYYY.-`, both `_log_intake`
  call sites in `api/lead_intake.py` / `api/whatsapp.py`, and the workspace
  shortcut label). Safe as a clean rename rather than a live migration,
  since this doctype was never deployed. Verified no stray references to
  the old name remain anywhere in the app, and that folder name / JSON
  `name` / controller class all agree — a mismatch there is exactly the
  kind of thing that fails silently until Frappe tries to load the module.
- Removed the descriptive help text from AlphaX Prospect's `Job Title`
  field (the "Reuses the standard Designation master..." note added in
  0.13.0) — the field itself is unchanged, just the on-form description.

## [0.14.0] — 2026-08-20
### Added
- **AlphaX Lead Intake**, a new doctype logging every inbound Lead-capture
  attempt through the two webhook-driven channels that previously left no
  visible record at all: `alphax_crm.api.lead_intake.capture()` (website
  forms, Meta/Google lead ads, generic API) and the WhatsApp handler's own
  Lead resolution. Each record captures channel, outcome (Success /
  Duplicate / Failed), the resulting Lead if one was created, a contact
  identifier, consent flag, error detail on failure, and the raw payload
  for audit. Deliberately scoped to just these two paths — Smart Import
  and manual entry already have their own visibility (import summaries,
  standard doc metadata), so aren't duplicated here.
  Added as a workspace shortcut ("Lead Intake", ahead of Prospect) for
  discoverability. Verified end-to-end with a stubbed run of `capture()`
  covering all three outcomes plus WhatsApp's separate logging call, and
  the channel-detection heuristic (meta/google/whatsapp/website/other).

## [0.13.4] — 2026-08-20
### Fixed
- Frappe Cloud rejected the previous release with "Invalid release" /
  `SyntaxError: invalid decimal literal` pointing at lines like
  `>>>>>>> 7b84d8994af65258f09478dcce5943e2659c1538` in `__init__.py`,
  `crm/followup.py`, `crm/prospect.py`, `hooks.py`, `setup/install.py`,
  and `setup.py`. Those are literal unresolved git merge-conflict markers,
  not something introduced by this app's own source — these release zips
  are full snapshots written directly, not incremental patches, and
  contain no conflict markers anywhere (checked). This most likely
  happened applying a prior zip via `git merge`/`git apply` against
  diverging history and committing before resolving the conflict.
  This release is a clean re-verified snapshot of the current app state
  (identical content to 0.13.3) with no merge markers of any kind —
  confirmed via `py_compile` across every `.py` file and a repo-wide grep
  for `<<<<<<<` / `=======` / `>>>>>>>`. Recommend replacing the app
  directory wholesale from this zip (or re-cloning) rather than merging
  it on top of the corrupted commit, to avoid re-introducing the same
  conflict.

## [0.13.3] — 2026-08-20
### Fixed
- Prospect → Lead auto-conversion failed with "Workflow State transition
  not allowed from Draft to Pending Review". Root cause: `_convert_to_lead`
  still force-set `lead.alphax_review_status = "Pending Review"` — the
  field governed by the now-superseded "AlphaX Lead Review" workflow
  (deactivated in 0.12.0). With "Lead Approval -CRM" active instead (field
  `workflow_state`, entry state "Draft", and no "Pending Review" state at
  all), that stale assignment tripped the new workflow's own transition
  validation. Both conversion paths (direct, and via Smart Lead) now check
  which workflow is actually active on Lead via a new
  `_active_lead_workflow_field()` helper, and only set
  `alphax_review_status` when that's genuinely the field the active
  workflow governs. Otherwise it's left untouched, so the Lead lands in
  its real entry state — currently "Draft" — the way it should. Verified
  against all three cases (new workflow active, old workflow active, no
  workflow active) via a stubbed run of the guard logic.

## [0.13.2] — 2026-08-20
### Changed
- The conversion-failure message from 0.13.1 was a one-time toast that
  vanished once dismissed. It's now **persistent**: two new fields on
  AlphaX Prospect, `Conversion Failed` (Check, shown in the list view and
  filterable) and `Conversion Error` (the actual message, shown on the
  form only while the flag is set). Both stay set — and a red banner stays
  on the form — until conversion actually succeeds, at which point they're
  cleared automatically. Covers both conversion paths, same as 0.13.1.
  Verified with an end-to-end simulation: a forced failure sets the flag
  and message and reverts the status; a subsequent successful retry
  clears both while leaving the (now-valid) status alone.

## [0.13.1] — 2026-08-20
### Fixed
- Setting a Prospect to a status configured to auto-convert (e.g.
  "Interested") would leave the status changed even when conversion
  failed (e.g. a required Lead field like Job Title was missing) —
  `on_update` runs after the Prospect's own status change is already
  committed, and the conversion attempt was wrapped in a try/except that
  only logged the error, silently. The Prospect was left showing
  "Interested" with no Lead behind it and no visible reason why.
  `on_update` now reverts the status back to what it was before the save
  (or the default status, if there was no "before" state) when conversion
  fails, and shows a clear red message explaining both that it reverted
  and the actual underlying error, instead of the failure only being
  visible in the Error Log. Covers both conversion paths (direct to Lead,
  and Prospect → Smart Lead → Lead), since the Smart Lead path is called
  from inside the same function and any failure there propagates through
  the same try/except. Verified end-to-end with a stubbed `on_update` run:
  a forced conversion failure correctly reverts the status and produces
  the expected message.

## [0.13.0] — 2026-08-19
### Changed
- **AlphaX Prospect "City"** changed from free-text Data to a Link against
  the **City** doctype (the same tree-structured master already used
  elsewhere on the site).
- **AlphaX Prospect "Job Title"** changed from free-text Data to a Link
  against the standard **Designation** master (reused rather than creating
  a new AlphaX-specific list, matching the "Business Domain" precedent set
  in 0.11.0). Seeded via a new idempotent `seed_job_titles()` (runs on
  install/migrate) with the 45 job titles supplied — kept verbatim,
  including a couple of likely typos ("Sales manger", "partener") and a
  literal "unknown" entry, since they may already be in use on existing
  records. Say the word and I'll clean those up.

### Added
- **Accounting Dimensions on Prospect are now opt-in and independently
  restricted**, via two new `AlphaX CRM Settings` fields:
  `Enable Accounting Dimensions on Prospect` (off by default) and
  `Prospect Dimension Fields` (comma list, default `cost_center` only).
  Lead and Opportunity are untouched — they keep getting every active
  Accounting Dimension unconditionally, exactly as before. Previously
  Prospect was already technically in the list of doctypes this
  mechanism could target, gated only by one global on/off switch shared
  with Lead/Opportunity — so turning it on for Prospect would have dumped
  all 4 active dimensions (Business Division, Employee Cost Center, Cost
  Center, Department) onto the calling-list form at once. Verified the
  filtering logic in isolation: enabling with the default setting yields
  Cost Center only; Lead/Opportunity are unaffected either way.
- **Meeting Type** (Online Meeting / On-site Meeting) on the Log Follow-up
  flow — new field on `AlphaX Follow-up`, shown (and required) only when
  Channel = "Meeting", threaded through `log_followup()`, the logged
  Communication's content, the activity-timeline summary, and the
  Follow-up History view.

## [0.12.2] — 2026-08-18
### Fixed
- Install failed on Frappe Cloud with "Module import failed for AlphaX
  Business Unit ... No module named
  'alphax_crm.alphax_crm.doctype.alphax_business_unit.alphax_business_unit'".
  The 0.12.0 child doctype only shipped its `.json` — missing the
  `alphax_business_unit.py` controller and `__init__.py` every doctype
  folder needs, so Frappe's sync step (which imports the controller module
  right after inserting the DocType) had nothing to import. Added both.
  Audited every other doctype folder in the app for the same gap (missing
  controller `.py` or `__init__.py`) — none found.

## [0.12.1] — 2026-08-18
### Fixed
- Deploy failed on Frappe Cloud / bench with "Could not find a compatible
  Frappe version in pyproject.toml" — `[tool.bench.frappe-dependencies]`
  declared a version constraint for `erpnext` but not for `frappe` itself,
  which Frappe Cloud requires. Added `frappe = ">=15.0.0,<16.0.0"`,
  matching the existing `erpnext` constraint and the site's actual
  versions (frappe 15.118.0 / erpnext 15.119.0).

## [0.12.0] — 2026-08-17
### Changed
- **Smart Lead's "Business & Service Dimensions" reworked**: the flat
  fields added in 0.11.0 (Business Division, Department, Employee Cost
  Center, Sub Services, Quoted Value, Contract Duration, Expected Closing
  Date) didn't match the real production data model and are **removed**.
  Replaced with a new **Business Units** child table
  (`AlphaX Business Unit`) mirroring production Lead's `Lead Business Unit`
  table field-for-field (Business Unit, Lead Description, Business Contact
  & Mobile, Business Contact Email, Expected Order Value, Payment Type,
  Expected Close Date) — a Lead can have several business units, each with
  its own contact and commercial terms, which the flat fields couldn't
  represent at all.
  `crm/smart_lead.py`'s default field map updated to match: rows copy
  straight into Lead's `custom_business_lead_unit` table on sync (same
  fieldnames on both sides, so Frappe's own table-field copy semantics
  handle it with no per-row transform code needed). Not independently
  re-verified against a live site since the maintainer doesn't have one
  available here — worth a spot-check in staging.
- **Approval workflow replaced**: "AlphaX Lead Review" (this app's own
  provisioned workflow, `alphax_review_status`-driven) is now deactivated
  in favor of **"Lead Approval -CRM"**, the customer's own process
  (Draft → Pending Approval → Approved, with a Returned for Correction
  loop; roles CRM Initiator / Sales Manager; field `workflow_state`).
  Provisioned by a new `setup_lead_approval_workflow()` in
  `setup/install.py`, following the exact same idempotent
  create-if-missing / reactivate-if-inactive pattern already used for
  "AlphaX Lead Review" — including the same supersession approach used
  when "AlphaX Lead Review" itself replaced the earlier "AlphaX Lead
  Workflow". Runs automatically via the existing `after_install` /
  `after_migrate` hooks — no manual script needed, just `bench migrate`.
  `setup_lead_workflow()` (the old provisioning function) is no longer
  called from either hook, so it won't fight the deactivation by
  re-enabling itself, but is left defined rather than deleted.

## [0.11.0] — 2026-08-12
### Added
- **Business & Service Dimensions on AlphaX Smart Lead**, brought over from
  production Lead: Business Division, Department, Employee Cost Center
  (Links), Sub Services (Select, copied verbatim from Lead — see note
  below), Quoted Value, Contract Duration, and Expected Closing Date.
  **Not** copied: Won/Lost Date (inapplicable to a pre-decision intake
  record), and a duplicate top-level "Business Line" field — Business Line
  is already captured per row in the existing `service_dimensions` child
  table, and adding a second, disconnected one would recreate the exact
  duplication problem this doctype exists to avoid. If Business Line is
  later configured as a shared Accounting Dimension, it applies to Smart
  Lead automatically with no code change.
- The existing `AlphaX Service Dimension` child table's `Business Line`
  field is now a Select using AlphaX's real business-line list (from
  Lead's `custom_business_line_`), instead of free text.
- New **Business Domain** field (`industry`, Link → Industry Type) on Smart
  Lead — reuses the same global, pre-seeded master already used by Prospect
  and Lead (rather than inventing a separate list), so values carry through
  the whole pipeline and "Create a New Industry Type" is available inline
  from the dropdown per standard Frappe Link behavior.
- `crm/smart_lead.py`'s default Smart Lead → Lead field map extended to
  cover all of the above (`industry`, `business_division`, `department`,
  `employee_cost_center`, `sub_services`→`sub_services_`, `quoted_value`,
  `contract_duration`→`custom_contract_duration`, `expected_closing_date`).
  **Note:** this default only applies if `AlphaX CRM Settings → Smart Lead →
  Field Map` is empty — if it's already been customized on your site, add
  matching rows there for the new fields to actually carry through to Lead.
- Two "smart" additions (my own judgment, not explicitly requested):
  - **Live duplicate check** — a new whitelisted `check_duplicate()` looks
    up Lead / Prospect / Smart Lead by email or mobile as soon as either is
    entered on the Smart Lead form, and writes a short match summary into
    a new read-only "Possible Duplicate(s)" field (non-blocking — the agent
    decides). Reuses the exact per-doctype email-field mapping fixed in
    Smart Import (`email_id` on Lead/Prospect, `email` on Smart Lead) so it
    doesn't repeat that bug.
  - **Data Completeness %** — Smart Lead now reuses the existing,
    config-driven Data Quality engine (`crm/data_quality.py`, the same one
    Lead uses) to show a live, non-blocking completeness score and report.
    Shows 100% until rules referencing Smart Lead's own fieldnames are
    added in Settings — Lead-only rules (e.g. `email_id`) are silently
    skipped for Smart Lead since the engine matches by fieldname presence.

## [0.10.3] — 2026-08-12
### Changed
- Smart Import's header matching was, throughout its entire history (0.3.2
  through the port in 0.10.0), a fixed, hand-maintained alias list — it only
  auto-corrected headers someone had explicitly anticipated, and silently
  dropped everything else (this is what caused 0.10.1/0.10.2's bugs). Added
  a generic normalization pass to `_field_map` and to alias/name matching:
  headers are now also compared case/spacing/punctuation-insensitively
  against target fieldnames and labels, so formatting variants like
  `Company_Name`, `EMAIL-ID`, `mobile no`, `Job_Title` map automatically
  without needing an alias entry. `FIELD_ALIASES`/`NAME_ALIASES` are still
  needed, and still used, for genuinely different vocabulary (e.g. "Work
  Email" for `email_id`) — that's a wording difference, not a formatting
  one, and can't be inferred generically.
  Verified against 6 deliberately mangled headers (mixed case, underscores,
  dashes, extra spaces): all 6 now map with zero unmapped columns.

## [0.10.2] — 2026-08-12
### Fixed
- Smart Import silently dropped every row's name (`Value missing for AlphaX
  Prospect: Prospect / Contact Name` on every row) whenever the source file
  used a raw fieldname-style header for the contact's name — e.g.
  `lead_name`, as produced by Lusha-style exports — rather than a human
  label like "Contact Name". `NAME_ALIASES` only recognized labels, so on a
  target whose own name field is spelled differently (`prospect_name` on
  Prospect, `first_name`/`last_name` on Lead/Smart Lead), the name column
  had no alias to match and was silently ignored. Verified against the
  actual reported file (`AlphaX_Leads_Import_Lusha.xlsx`): `lead_name` now
  correctly derives `prospect_name` on Prospect and `first_name`/`last_name`
  on Lead and Smart Lead.

## [0.10.1] — 2026-08-12
### Fixed
- Smart Import crashed with `Unknown column 'tabAlphaX Smart Lead.email_id'`
  whenever duplicate-checking ran against Smart Lead while importing into
  Prospect or Lead (its dedup filter reused the source doctype's field name
  — `email_id` — instead of Smart Lead's own `email` field, and the
  remap only fired when the row happened to carry an `email` key rather
  than being based on which target doctype was actually being queried).
  `_is_duplicate` now looks up the correct email field per doctype
  (`email_id` for Lead/Prospect, `email` for Smart Lead) before building
  each query.

## [0.10.0] — 2026-08-12
### Added
- **Smart Import**, back from the 0.4.1/0.4.3 line and ported onto the
  current schema. A "Smart Import" button (group: AlphaX) on the AlphaX
  Prospect list view uploads a CSV/TSV/XLSX, auto-scans and maps columns
  (including known aliased export headers — "Work Email", "Contact Name",
  etc.), and imports into **any of the three data-entry targets**: AlphaX
  Prospect, Lead, or AlphaX Smart Lead. Switching the target in the dialog
  re-scans the file against that doctype's own fields.
- **Generic missing-master handling** on import: any Link field on the
  chosen target (Lead Source, Territory, Industry Type, AlphaX Prospect
  Status, Branch, ...) that references a value not yet in the system can be
  auto-created or left blank, per master doctype — this now also covers
  Prospect and Smart Lead's Link fields, not just Lead's, since both gained
  Link-typed fields after 0.4.x.
- Duplicate detection (email/mobile) on import now also checks AlphaX Smart
  Lead, not just Lead and Prospect.
- `alphax_skip_ai` is now actually honored on Lead `after_insert` (previously
  set by the importer but never read) so the "Run AI classification" import
  toggle genuinely suppresses per-row AI jobs when left unchecked.
- New hidden `import_batch` field on AlphaX Prospect, stamped on rows created
  via Smart Import for traceability.

## [0.9.0] — 2026-08-11
### Added
- **Smart Lead** (`AlphaX Smart Lead`): a clean, canonical data-entry doctype
  that maps into the (over-customized) ERPNext Lead on save via a **configurable
  field map** (`AlphaX Smart Lead Map` in Settings) with transforms (normalize
  mobile, title/upper/lower/trim). One field per concept, ERPNext masters as
  Links (Branch, User, Territory, Lead Source, Cost Center).
- **Multi cost-center** service dimensions child table (one lead → many
  businesses, with split %); primary maps to the Lead's Cost Center dimension.
- **Saudi National Address** block + a Verify action (SPL API creds in Settings;
  stub until credentials are wired). Combined address written to the Lead.
- **Prospect convert target** now honoured: a Prospect can convert directly to a
  Lead, or via a Smart Lead that maps to the Lead.
- Lead custom fields: Smart Lead link, National Address. Default field map seeded.

## [0.8.2] — 2026-08-11
### Fixed
- Install error `NameError: name 'seed_default_settings' is not defined`. An
  earlier edit had merged that function's body into `setup_accounting_dimensions`
  and dropped its `def` header; restored it as a separate function. Added an AST
  audit so any function called by install/migrate/patches must be defined.

## [0.8.1] — 2026-08-11
### Fixed
- Install error `No module named 'alphax_crm.alphax_crm.doctype.alphax_follow_up'`.
  Frappe scrubs hyphens to underscores, so the `AlphaX Follow-up` doctype folder
  must be `alphax_follow_up` (and the `AlphaX Follow-ups Due` report folder
  `alphax_follow_ups_due`). Renamed both folders/files to match; doctype/report
  names unchanged.

## [0.8.0] — 2026-08-11
### Added
- **Complete follow-up mechanism** (`AlphaX Follow-up`): every touch records
  channel, direction, outcome, duration, summary, next action and next
  follow-up date. On save it threads a Communication into the activity timeline
  (full history), stamps last-activity, pushes the next date onto the record and
  raises a ToDo reminder. Works on Lead, Prospect and Opportunity.
- **Log Follow-up** and **Follow-up History** actions on all three forms.
- **Follow-ups Due** report: latest next-step per record, overdue flagged.

## [0.7.0] — 2026-08-11
### Added
- **Configurable report fields & filters**: a Settings table
  (`AlphaX Monitor Field`) to add any field (dimensions like Cost Center /
  Business Unit, Territory, etc.) as a **column** and/or **filter** in the
  Activity Monitor and Owner Summary reports — no code. Dimension filters are
  rendered dynamically (Link where possible). Seeded from active dimensions.
- **Prospect convert target** setting: convert a Prospect either directly to a
  Lead, or (forward-compatible) via a Smart Lead data-entry doc that maps into
  the ERPNext Lead on submit.

## [0.6.0] — 2026-08-11
### Added
- **Accounting dimensions on CRM documents**: auto-adds Link fields for whatever
  dimensions are activated in ERPNext (Cost Center, Department, and any active
  Accounting Dimension such as Business Unit) to Lead, Prospect and Opportunity.
  Values carry over on Prospect → Lead conversion. Toggle in Settings.
- **Activity monitor extended to Prospect and Opportunity**: last activity
  (who/what/when) + idle days now tracked on all three documents, including
  status-change capture; daily idle refresh covers all three.
- **Owner Activity Summary report** (Lead / Opportunity / Prospect): per
  salesperson open count, average idle, max idle, overdue count and %.
- **Backfill**: one-time seeding of last-activity from each record's newest
  existing Communication/Comment (runs via the v0_6 patch; re-runnable).

## [0.5.0] — 2026-08-11
### Added
- **Lead Activity Monitor** (configurable): tracks last activity per lead —
  when, who, and what (calls, emails, WhatsApp, comments, status/review changes)
  — plus idle days on open leads. New Lead fields: Last Activity By / Type /
  Summary and Idle Days, with a form headline indicator.
- **Configurable monitored statuses** in Settings (`AlphaX Monitored Status`):
  choose which statuses are monitored, mark one as **Default**, and set a per-
  status idle threshold (fallback: default threshold). Daily scheduler refreshes
  idle days.
- **On-screen tool**: `AlphaX Lead Activity Monitor` script report with a Status
  multiselect (defaults to the configured default), owner and idle-over filters,
  overdue highlighting; plus a Lead-form status selector that opens it.

## [0.4.1] — 2026-08-03
### Added
- **Log a Call** action on Prospect and Lead (provider-independent): records
  each call as a phone `Communication` — direction, outcome, duration, notes,
  optional next follow-up — so it appears in the activity timeline as call
  history. Updates last-contacted / last-activity. Adds a **Call History** view
  (Communications filtered to phone) on both forms.

## [0.4.0] — 2026-07-08
### Added
- **Prospect (pre-lead) layer** — `AlphaX Prospect` doctype owned by the
  creating salesperson, with contact and follow-up fields.
- **Configurable status labels** — `AlphaX Prospect Status` master; add/remove
  labels as records, each mapped to a behavior (Convert to Lead, Close,
  Mark Unreachable, Schedule Follow-up, None). Ships 6 seeded labels.
- **Prospect → Lead automation** — setting a Prospect to an "Interested"
  (Convert to Lead) status auto-creates a Lead keeping the **same owner** and
  entering the review workflow at *Pending Review*; idempotent.
- **Lead review workflow** — `AlphaX Lead Review`: Pending Review →
  Approve / Return for Correction / Reject, with Return → Resubmit loop. Runs on
  a dedicated `alphax_review_status` field; legacy status workflow auto-deactivated.
- **AlphaX Lead Reviewer** role and three review notifications (pending review,
  returned for correction, approved).
- Settings: *Prospect → Lead* section (auto-convert, send-for-review toggles).

## [0.3.1] — 2026-07-06
### Fixed
- Moved the data-quality patch to the `[post_model_sync]` phase so the
  `dq_rules` table field exists before seeding (fixes `NoneType ... options`
  on migrate). Seeders hardened to no-op if invoked before schema sync.

## [0.3.0] — 2026-07-06
### Added
- **Data Quality Gate** — per-field completeness + correctness rules
  (`AlphaX Data Quality Rule`), KSA-aware validators (Saudi mobile, VAT,
  National ID/Iqama, CR, email, URL, regex, min-length), consolidated blocking
  message at qualify/convert, completeness score, and live client feedback on
  the Lead form.

## [0.2.0] — 2026-07-01
### Added
- **WhatsApp Business (Cloud API) intake** — single webhook for Meta
  verification + inbound events, `X-Hub-Signature-256` validation, message
  de-duplication, resolve-or-create Lead, threaded Communication, bilingual
  auto-acknowledgment (text/template), optional media download.

## [0.1.0] — 2026-06-30
### Added
- Channel-agnostic token-secured lead intake webhook.
- Lead de-duplication, rule-driven lead scoring, hot-lead auto-Opportunity.
- Assignment/routing seed, follow-up SLA, daily stale-deal detection
  (notify / least-loaded reassign).
- PDPL consent tracking + retention scheduler (anonymize / delete).
- Notifications, workspace, and a single `AlphaX CRM Settings` configuration
  doctype. Self-installing on migrate.

[0.9.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.9.0
[0.8.2]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.8.2
[0.8.1]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.8.1
[0.8.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.8.0
[0.7.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.7.0
[0.6.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.6.0
[0.5.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.5.0
[0.4.1]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.4.1
[0.4.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.4.0
[0.3.1]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.3.1
[0.3.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.3.0
[0.2.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.2.0
[0.1.0]: https://github.com/jamunachi08/alphax_crm/releases/tag/v0.1.0
