# Overview

Auditize aims to deliver powerful audit log management capabilities to your software without the burden of developing an in-house solution.

It is written in Python, it provides a REST API written in [FastAPI](https://fastapi.tiangolo.com) and a web interface written in [React](https://react.dev). It uses [PostgresQL](https://www.postgresql.org/) as a database and [Elasticsearch](https://www.elastic.co/elasticsearch) for log storage and search.

Here are the core concepts of Auditize:

## Log Repositories

Log Repositories (also referred to as "Repositories" or "Repos") serve as containers for logs. Each Log Repository is associated with a **dedicated Elasticsearch index**, ensuring strong isolation between logs. They allow you to set up specific roles and settings, such as a retention periods or statuses.

You can set up one or more repositories based on your needs. However, to ensure logs consistency you should make sure that a given log repository only contains logs from the same application running in the same environment. You should for instance avoid mixing logs from a pre-production and production environment or logs from different unrelated applications in the same repository.

The following settings can be configured for a repository:

- Retention period: the time after which logs are automatically deleted
- Status:
    - Enabled: logs can be written and read
    - Read-only: logs can only be read
    - Disabled: logs cannot be read nor written
- [Log i18n Profile](#log-i18n-profiles): the profile used to translate logs in the web interface


## Users

Users are meant to access Auditize through the web interface. See [API keys](#api-keys) if you want to access the REST API programmatically.
When a user is created, they will receive an email with a link to set their password (make sure that [SMTP settings](config.md) are properly set). Once the password it set, the user will be able to log in to the web interface. Please refer to the [Roles](#roles) section for details about what users can access.

!!! note
    You'll notice that the Log Writer role can be granted to a user while it's not possible to send logs through the web interface. This is because the roles of a user also determine what roles they [can grant to others](#granting-roles).


## API keys

API keys are used to access Auditize programmatically through the REST API. Like [Users](#users), API keys have a set of [Roles](#roles). When a new API key is created, a secret is generated and only shown once. A new secret can be generated for an existing API key (if you lose the secret for instance). In this case, the former secret will no longer be valid.


## Roles

!!! info
    In this section, we'll refer to "users" but the same applies to API keys.

Roles are used to provide access to certain features of Auditize. Roles can be set on [Users](#users) and [API keys](#api-keys). Each role gives a set of permissions, and a user can have several roles: their permissions are then combined. A user without any role has no access to any resource or log.

Roles apply to the whole Auditize instance, except [log roles](#log-roles) which can also be granted on specific repositories only.


### Overall roles

Overall roles combine permissions that are also covered by more specific roles.

- **Admin**: every permission, on the administration and on all repositories
- **Configuration Viewer**: read-only access to the configuration (repositories, Log i18n Profiles, users and API keys), not to the logs

!!! warning
    The Admin role should be granted with caution and be limited to a small number of users. Granting more specific roles to users is recommended.


### Administration roles

Administration roles allow users to manage a specific type of resource.

- **User Manager**: read and write users and their roles
- **API Key Manager**: read and write API keys and their roles
- **Repository Manager**: read and write repositories and Log i18n Profiles


### Log roles

Log roles control the access to the logs.

- **Log Reader**: view logs
- **Log Writer**: send logs to the Auditize API

These roles can be granted at two levels:

- **All repositories**: every repository, including future ones
- **Per repository**: selected repositories only. At this level, the Log Reader role can be restricted to certain log entities by enabling "Partial reading" and selecting the entities.

!!! note
    When a user creates a repository, they are automatically granted the Log Reader and Log Writer roles on this repository (unless they already have them on all repositories).


### Granting roles

When a user is allowed to manage Users or API keys (through the User Manager or API Key Manager role), the roles they can grant or revoke are the ones they have themselves. For example, a user who has the User Manager role and the Log Reader role on a given repository can grant these two roles to other users, but not the Log Writer role for instance. A user with the Admin role can grant any role.

Please note that:

- a log role granted on all repositories also allows the user to grant this role on any specific repository
- you need the Log Reader role without entity restrictions on a repository to grant the Log Reader role (with or without entity restrictions) on this repository to other users


### Roles normalization

When saving roles, they are normalized to ensure consistency and avoid possible side effects in future role updates. The normalization process is as follows:

- if a user has the Admin role, every other role is removed
- if a user has the Log Reader role on all repositories, any Log Reader role explicitly granted on a specific repository (with/without log entity restrictions) is removed
- if a user has the Log Writer role on all repositories, any Log Writer role explicitly granted on a specific repository is removed
- if a user has the Log Reader role on a repository both with and without log entity restrictions, only the unrestricted one is kept


## Log i18n Profiles

Auditize supports the internationalization of both the web interface and the logs themselves. Log internationalization is managed through Log i18n Profiles. Log i18n Profiles let you upload translation files for the languages you want to support (and are supported by Auditize).
The log translation applies to log fields whose value is considered to be a key. Here are the log field type that can be translated:

- `action_type`
- `action_category`
- `actor_type`
- `actor_custom_field` (extra field names of the actor)
- `actor_custom_field_enum_value` (extra field enum values of the actor)
- `source_field` (field names within the source)
- `source_custom_field_enum_value` (extra field enum values of the source)
- `detail_field` (field names within the details)
- `detail_custom_field_enum_value` (extra field enum values of the details)
- `resource_type`
- `resource_custom_field` (extra field names of the resource)
- `resource_custom_field_enum_value` (extra field enum values of the resource)
- `tag_type`
- `attachment_type`

Example of a translation file:

```json
{
  "action_type": {
    "job_offer_creation": "New job offer",
    "job_offer_close": "Job offer closed",
    "job_application": "Job application",
    "job_application_status_change": "Job application status change",
    "user_creation": "User creation",
  },
  "action_category": {
    "job_offers": "Job offers",
    "job_applications": "Job applications",
    "user_management": "User management"
  },
  "detail_field": {
    "granted_role": "Granted role",
    "job_title": "Job title",
    "reason": "Reason",
    "comment": "Comment",
    "status": "Status",
  },
  "detail_custom_field_enum_value": {
    "granted_role": {
      "admin": "Administrator",
      "user": "User"
    },
    "status": {
      "pending": "Pending",
      "approved": "Approved",
      "rejected": "Rejected"
    }
  },
  "source_field": {
    "application": "Application",
    "application_version": "Application version",
    "job_board": "Job board",
  },
  "resource_type": {
    "user": "User",
    "job_offer": "Job offer",
    "applicant": "Candidate"
  },
  "resource_custom_field": {},
  "actor_type": {
    "applicant": "Candidate",
    "user": "User"
  },
  "actor_custom_field": {
    "email": "Email"
  },
  "attachment_type": {
    "resume": "Resume"
  },
  "tag_type": {
    "applicant": "Candidate"
  }
}
```

!!! note
    Auditize currently supports English and French.
