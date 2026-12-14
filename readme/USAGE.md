Everything lives under the _Content_ app, in _Content > Configurations_, visible to
content users.

The module ships no configurations. Create one per channel or account, with a code the
agent will select it by (for example `cristian-linkedin`), then fill its pillars,
angles, posting window, key dates and sources.

Set _Postiz Channel ID_ to the id of the Postiz channel the agent schedules approved
posts on. Without it, the agent cannot approve drafts.

In the _Links_ tab, add the website pages posts may link to. Give each one a product
(the prospecting profile name, for example `Seedian MCP`) and/or the pillars it fits,
and a description of the page. Leave _Link Placement_ on _Alternate_ while comparing
the last line of the post with the first comment, then set the winner.

Put the content agent's Odoo user in _Content / User_, so it can read the
configurations and the prospecting profiles, and the people who edit them in
_Content / Manager_.
