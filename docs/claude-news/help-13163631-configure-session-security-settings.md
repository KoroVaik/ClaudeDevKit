Skip to main content
EnglishFrançaisDeutschBahasa IndonesiaItaliano日本語한국어PortuguêsPусский简体中文Español繁體中文
English
Search⌘K
Claude
Pro, Max, and Ultra plans
Team and Enterprise plans
Identity management (SSO, JIT, SCIM)
Claude Cowork
Claude Code
Claude Desktop
Claude Mobile apps
Claude API and Console
Connectors
Claude in Chrome
Claude for Education
Privacy and legal
Safeguards
Amazon Bedrock
Configure session security settings
Updated over a week ago
Copy for LLM
This feature is available to Owners, Primary Owners, and members with a custom role that has the Identity & Access permission set to "Can manage" on Enterprise plans. It is also available to Console Admins.
Session duration controls allow you to set a maximum session length for all users in your organization. When enabled, users will need to sign in again after the specified period, even if they've been actively using Claude. This helps protect your organization by limiting how long a compromised session could remain valid.
Enable session length settings
For Enterprise Admins
Log in to your Enterprise organization as an Owner, Primary Owner, or member with a custom role that has the Identity & Access permission set to "Can manage."
Navigate to Organization settings > Organization and access.
Locate the Security section.
Click "Enable" next to Shortened session length, then select a duration from the dropdown: 1 day, 7 days, 14 days, or 28 days.
Confirm your selection by clicking "Enable."
For Console Admins
Log in to your Console account as an Admin.
Go to the Security page.
Locate the Policies section.
Click "Enable" next to Shortened session length, then select a duration from the dropdown: 1 day, 3 days, or 7 days.
Confirm your selection by clicking "Enable."
What happens after enabling shortened session length?
Existing sessions older than the selected duration will expire immediately.
Other active sessions will expire no later than the selected duration.
Users whose sessions expire will be directed to sign in again.
Update session duration
You can change the session duration at any time by selecting a new value from the dropdown. If you select a shorter duration:
Sessions older than the new duration will expire immediately.
Sessions scheduled to expire beyond the new duration will have their expiration shortened accordingly.
Disable session length settings
To disable session duration, select "Disable" next to Shortened session length. Existing active sessions will continue to expire at their scheduled time. New sessions will return to default behavior, where sessions remain active as long as the user stays active.
Users in multiple organizations
If a user belongs to multiple organizations with different session duration settings, the shortest duration will be applied. For example, if a user is a member of Organization A (7-day limit) and Organization B (28-day limit), their sessions will expire after seven days. This is because a single session is used across all their organizations, so the most restrictive setting takes precedence.