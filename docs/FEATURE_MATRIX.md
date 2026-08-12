# White-Label Wedding Studio — Feature Matrix

| Area | Included | No-code business control |
|---|---:|---:|
| Premium responsive wedding photography/film public site | Yes | Theme/content/settings |
| Full-screen portfolio slider + image grid | Yes | Yes |
| Photography portfolio + galleries | Yes | Yes |
| Films / stories | Yes | Yes |
| Packages, categories, inclusions, add-ons | Yes | Yes |
| Package price visibility | Yes | Yes |
| Date/time availability with photographer/cinematographer capacity | Yes | Capacity/settings |
| Temporary booking holds | Yes | Duration |
| Website booking | Yes | Enable/disable |
| Place booking through WhatsApp | Yes | Number/message/enable |
| bKash, Nagad, bank and manual payment methods | Yes | Add/edit/disable |
| Transaction reference + proof upload | Yes | Method requirements |
| Staff payment verification | Yes | Workflow |
| Client + admin booking/payment emails | Yes | Email settings/environment |
| Invoice serial `INVYYYYMMDD-slot` | Yes | Prefix + slot boundaries |
| Invoice PDF + terms + email action | Yes | Identity/terms |
| Versioned service contract + PDF | Yes | Template/title |
| Client contract acceptance/signing page | Yes | Workflow/template |
| Studio countersignature + audit/hash | Yes | Workflow |
| Invoice → contract synchronized snapshots | Yes | Protected historical records |
| Multi-event booking schedule | Yes | Yes |
| Crew assignment and unavailability | Yes | Yes |
| Business event calendar | Yes | Yes |
| Clients and inquiries | Yes | Yes |
| Contact form + admin notification | Yes | Yes |
| Logo, favicon, colors, background, typography | Yes | Yes |
| Header/footer/navigation/social/contact | Yes | Yes |
| Animations and motion speed | Yes | Yes |
| Page content and reusable sections | Yes | Yes |
| Dedicated `/management/` dashboard | Yes | Business staff |
| Dedicated `Customize Website` control center | Yes | Business staff |
| Technical `/secure-admin/` fallback | Yes | Super/admin |
| PostgreSQL/Render/Gunicorn/WhiteNoise production foundation | Yes | Environment/deployment |

## Deliberate boundaries

The CMS does not pretend that arbitrary new application code is a setting. A brand-new external payment gateway API, authentication redesign, new booking algorithm, or other security-critical application logic requires normal development and testing. Existing business content, supported payment instructions, visual theme and booking rules are configurable without coding.
