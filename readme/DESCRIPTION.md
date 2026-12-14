Holds what an AI content agent publishes on each channel or account, so people who don't
code can change it from Odoo without a deploy. The agent reads a configuration once at
the start of each run, so an edit applies on its next run.

- A **Content Configuration** per channel or account, picked by the agent through its
  unique **code** (unique among active configurations). It holds:
  - the channel (only a personal LinkedIn profile for now) and the post formats (text);
  - the **pillars**: the themes the agent writes about, each with a stable code, a
    label, a description that reaches the agent's prompts and a **weekly quota** of
    posts. The weekly total is the sum of the quotas;
  - the **angles**: ways of framing a post, each with a code, a label and a description;
  - the **posting window**: time zone, weekdays, and the earliest and latest local time
    a post may go out;
  - **key dates** worth planning around, such as paydays or sales events;
  - the **links**: pages of the website a post may link to, each with its URL (without
    `utm_` parameters, which the agent adds), a description of the page, and the
    product (a prospecting profile name) and pillars it fits. The **link placement**
    says where a post's link goes: the last line of the post, the first comment, or
    alternating between both to compare them;
  - the **idea sources**: news queries with their country and language, LinkedIn
    research queries (research only, never run with the publishing account), and the
    Search Console site with how many days and top queries to read. Queries are plain
    text with one query per line.
- The codes of pillars and angles are what the agent stores, so they cannot change after
  creation and stay unique in their configuration, archived ones included. Labels and
  descriptions are safe to edit. Archive a pillar or angle to retire it without losing
  its history: the agent only reads active ones.
- The agent's own code decides whether a post gets a link and which one: first a link
  for the idea's product, then one for the post's pillar, at most one post in four. That
  limit is fixed in the agent's code; this module does not set it. Archive a link to
  retire it.
- Changes to the posting window, the sources, the link placement and the pillars'
  weekly quotas are logged in the configuration's chatter.
- The configuration is checked when saved: at least one format and one weekday, the
  earliest time before the latest (both between 00:00 and 23:59), no negative quota, and
  at least 1 Search Console day and top query. A link needs an http or https URL without
  `utm_` parameters, unique among the configuration's active links (ignoring the case
  of the scheme and host and a trailing slash), a product or at least one pillar, and
  only pillars of its own configuration. Spaces around the URL are removed and its
  scheme and host are saved in lowercase.
- Two groups under the **Content** category: **User** reads the configurations and
  **Manager** creates, edits and deletes them. **User** also reads the prospecting
  profiles of `crm_prospecting`, so the agent can match ideas and links to a product.
