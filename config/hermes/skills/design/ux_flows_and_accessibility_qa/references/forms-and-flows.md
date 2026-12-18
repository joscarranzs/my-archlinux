# Forms, validation and clear flows

How to design and audit form interaction so users can finish without guessing. Sources: WCAG 2.2 (1.3.5, 3.3.1-3.3.4, 3.3.7, 3.3.8), GOV.UK Design System (question protocol, error summary, error message).

## Flow structure

- Question protocol: before designing, list every field with why it is needed, what it feeds and how it will be verified. Drop fields with no answer.
- One thing per page (GOV.UK pattern): one decision or one question per step; merge only when user research supports it.
- Put eligibility checks first; branch so people answer only what applies to them.
- Multi-step: show progress ("Step 2 of 4"), keep back and cancel visible, preserve entered data when going back.
- Exit everywhere: a visible cancel/close and an undo for destructive actions (Nielsen #3).
- Autosave long forms; warn before losing unsaved data on navigation.
- Consistent help: contact and help links in the same relative order on every page (3.2.6).
- Status and result screens: confirm what happened, what is next, and how to get back to it.

## Labels, hints and purpose

- Visible labels above the field, always present; never placeholder-only. `for`/`id` pair or wrapping `<label>`.
- Hint text before the input when the expected format is not obvious ("For example, 27 3 2007").
- Required fields marked with text, not only an asterisk; optional fields marked optional.
- `type` and `inputmode` pick the keyboard: email, tel, url, numeric, decimal. Do not block typing valid formats with keydown filters.
- WCAG 1.3.5: set `autocomplete` on personal fields. Common tokens:

| Field | autocomplete |
| --- | --- |
| Full name | name |
| Given / family name | given-name, family-name |
| Email | email |
| Username | username |
| Current / new password | current-password, new-password |
| One-time code | one-time-code |
| Phone | tel |
| Street, line2, city, postcode | street-address, address-line2, address-level2, postal-code |
| Country | country |
| Birthday | bday |
| Card number, expiry, CVC | cc-number, cc-exp, cc-csc |

- Do not use `autocomplete="off"` on name, email, address or password fields.
- One field per concept: date of birth is three inputs (day, month, year), not one free-text box.

## Validation timing and wording

- Allow submission at any time; validate on submit, then revalidate on blur or change for fields already in error.
- Never validate on every keystroke in a way that shows errors while a valid value is half-typed.
- Trim and normalise; accept spaces, dashes and country formats; do not reject an email because of case.
- Do not clear user input on error; keep everything typed (3.3.7).
- Error text says what is wrong and how to fix it, using the same words as the label: "Enter a date in the past" beats "Invalid date" (3.3.1 + 3.3.3).
- Mark the field with `aria-invalid="true"` and wire the message via `aria-describedby`; the message stays in text with an icon, never colour alone.
- Inline message goes next to the field; on submit, an error summary at the top of the page lists each error as a link to its field, receives focus, and uses `role="alert"`.
- GOV.UK details: heading "There is a problem", identical wording in summary and inline, and an "Error: " prefix in the page `<title>`.
- Put the error message in a live region only if it is not shown next to a focused field; avoid duplicate announcements.
- Server errors follow the same shape; never replace the form with a generic error page containing only a code.

## Error prevention (3.3.4)

- Legal, financial or data-deleting actions: review, confirm, undo, or a confirmation step with the key data restated.
- Destructive buttons: specific verb ("Delete 14 files", not "OK"); danger styling is secondary to the label.
- Check for accidental submission: disable double-submit on the client while keeping the accessible name and focus position.

## Accessible authentication (3.3.8)

- No cognitive function test as the only path: no password-recall puzzles, no unlabelled CAPTCHAs, no code transcription without an alternative.
- Allow paste in every field, including password and OTP; never intercept paste or autofill.
- Support password managers: `autocomplete` tokens, proper input types, no custom keydown handlers on login fields.
- Offer show/hide password as a toggle button with that accessible name; do not auto-clear fields on failure.
- One-time codes use `autocomplete="one-time-code"`, `inputmode="numeric"` and accept codes pasted from SMS or a manager.
- Prefer passkeys, magic links or SSO where the product can; if email-link auth is used, keep the link working on a different device.
- Do not force re-authentication mid-form without preserving the entered data.

## QA prompts for a flow

1. Can a first-time user finish the happy path without help? Where do they pause?
2. What happens on every error: is the message readable, specific, wired, and focused?
3. Back button, refresh mid-flow, and network failure: is data kept or clearly lost?
4. Would a keyboard-only user and a screen-reader user hear the same instructions and errors?
5. Is any step asking again for data already given in this flow?

## Sources

- GOV.UK form structure: https://www.gov.uk/service-manual/design/form-structure
- GOV.UK error summary: https://design-system.service.gov.uk/components/error-summary/
- GOV.UK error message: https://design-system.service.gov.uk/components/error-message/
- WCAG 1.3.5 Identify Input Purpose: https://www.w3.org/WAI/WCAG22/Understanding/identify-input-purpose.html
- WCAG 3.3.1 Error Identification: https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html
