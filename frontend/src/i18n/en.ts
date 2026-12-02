export default {
  navigation: {
    management: "Management",
    repositories: "Repositories",
    users: "Users",
    apikeys: "API Keys",
    logs: "Logs",
    logi18nprofiles: "Log Translations",
    preferences: "Preferences",
    logout: "Logout",
    about: "About",
  },
  language: {
    fr: "French",
    en: "English",
  },
  repo: {
    repo: "Repository",
    repos: "Repositories",
    storage: "Storage",
    lastLog: "Last log",
    form: {
      name: {
        label: "Name",
        placeholder: "Repository name",
        required: "Repository name is required.",
      },
      logI18nProfile: {
        label: "Translations",
        placeholder: "Select a log translation profile",
      },
      retentionPeriod: {
        label: "Retention period",
        placeholder: "Retention period in days",
      },
      status: {
        label: "Status",
        value: {
          enabled: "Enabled",
          readonly: "Read-only",
          disabled: "Disabled",
        },
      },
      downloadTranslationTemplate: "Download log translation template",
    },
    create: {
      title: "Create a repository",
    },
    edit: {
      title: "Edit repository",
    },
    list: {
      title: "Repositories",
      column: {
        name: "Name",
        id: "ID",
        status: "Status",
        retentionPeriod: "Retention",
        retentionPeriodValue: "{{days}}d",
        logs: "Logs",
        storage: "Storage",
        lastLog: "Last log",
        viewLogs: "View logs",
      },
      emptyStateMessage:
        "No repositories have been created yet.\nRepositories are used to store logs, you must create one to start logging into Auditize.",
    },
    delete: {
      confirm:
        "Do you confirm the deletion of the log repository <1>{{name}}</1>?",
    },
  },
  logi18nprofile: {
    logi18nprofile: "Translation profile",
    logi18nprofiles: "Log translation profiles",
    form: {
      name: {
        label: "Name",
        placeholder: "Profile name",
        required: "The profile name is required.",
      },
      file: {
        label: "Translation file for: {{lang}}",
        choose: "Select file",
        configured: "Translation configured",
      },
      downloadTranslation: "Download translation",
    },
    create: {
      title: "Create a log translation profile",
    },
    edit: {
      title: "Edit log translation profile",
    },
    list: {
      title: "Log Translations",
      column: {
        name: "Name",
        langs: "Languages",
      },
      noLangs: "none",
      emptyStateMessage:
        "No log translation profiles have been created yet.\nThe log translation profiles allow you to translate the log content into different languages.",
    },
    delete: {
      confirm:
        "Do you confirm the deletion of the log translation profile <1>{{name}}</1>?",
    },
  },
  user: {
    user: "User",
    form: {
      firstName: {
        label: "First Name",
        placeholder: "User's first name",
        required: "First name is required.",
      },
      lastName: {
        label: "Last Name",
        placeholder: "User's last name",
        required: "Last name is required.",
      },
      email: {
        label: "Email",
        placeholder: "User's email",
        required: "Email is invalid.",
      },
      language: {
        label: "Language",
      },
    },
    list: {
      title: "Users",
      column: {
        name: "Name",
        email: "Email",
        permissions: "Permissions",
        authenticatedAt: "Last login",
      },
    },
    create: {
      title: "Create a user",
    },
    edit: {
      title: "Edit user",
    },
    delete: {
      confirm: "Do you confirm the deletion of the user <1>{{name}}</1>?",
    },
  },
  apikey: {
    apikey: "API Key",
    list: {
      title: "API Keys",
      column: {
        name: "Name",
        permissions: "Permissions",
      },
      emptyStateMessage:
        "No API keys have been created yet.\nAn API key is required to authenticate requests to the API when sending logs to Auditize for instance.",
    },
    form: {
      name: {
        label: "Name",
        placeholder: "Key name",
        required: "Key name is required.",
      },
      key: {
        label: "Secret Key",
        placeholder: {
          create: "The secret will be displayed once the key has been saved",
          update:
            "You can generate a new secret by clicking the refresh button",
        },
      },
    },
    create: {
      title: "Create an API key",
    },
    edit: {
      title: "Edit API key",
    },
    delete: {
      confirm: "Do you confirm the deletion of the API key <1>{{name}}</1>?",
    },
  },
  log: {
    log: "Log",
    logs: "Logs",
    date: "Date",
    dateFrom: "From",
    dateTo: "To",
    action: "Action",
    actionCategory: "Action category",
    actionType: "Action type",
    actor: "Actor",
    actorType: "Actor type",
    actorName: "Actor name",
    actorRef: "Actor ref.",
    source: "Source",
    resource: "Resource",
    resourceType: "Resource type",
    resourceName: "Resource name",
    resourceRef: "Resource ref.",
    detail: "Detail",
    details: "Details",
    tag: "Tag",
    tags: "Tags",
    tagType: "Tag type",
    tagTypes: "Tag types",
    tagName: "Tag name",
    tagNames: "Tag names",
    tagRef: "Tag refs.",
    tagRefs: "Tag refs.",
    hasAttachment: "Has attachment",
    attachment: "Attachment",
    attachments: "Attachments",
    attachmentType: "Attachment type",
    attachmentTypes: "Attachment types",
    attachmentMimeType: "Attachment MIME type",
    attachmentMimeTypes: "Attachment MIME types",
    attachmentName: "Attachment name",
    attachmentNames: "Attachment names",
    attachmentRef: "Attachment ref.",
    attachmentRefs: "Attachment refs.",
    downloadAttachment: "Download attachment",
    downloadLog: "Download log as JSON",
    entity: "Entity",
    entitySelector: {
      selectedCount: "{{count}} selected",
    },
    list: {
      columnSelector: {
        tooltip: "Select columns",
        reset: "Reset columns",
      },
      searchParams: {
        apply: "Apply",
        clear: "Clear",
        more: "More parameters",
      },
      documentTitle: "Logs",
      noResults: "No results",
      noRepos: "No repositories have been created yet.",
      createRepoShortcut:
        "You can create a repository by clicking <1>here</1>.",
      loadMore: "Load more",
      untilMustBeGreaterThanSince:
        "The end date must be greater than the start date",
    },
    moreActions: "More actions",
    view: {
      name: "Name",
      type: "Type",
      ref: "Reference",
    },
    export: {
      export: "Export",
      csvExportDefault: "Export as CSV (default columns)",
      csvExportCurrent: "Export as CSV (selected columns)",
      jsonlExport: "Export as JSONL",
    },
    filter: {
      filter: "Filter",
      filters: "Filters",
      favoriteFilters: "Favorite filters",
      save: "Save filter",
      saveChanges: "Save filter changes",
      saveAsNew: "Save filter as new",
      updateError: "Unable to update filter",
      updateSuccess: "The filter has been updated",
      manage: "Manage filters",
      dirty: "Filter has unsaved changes",
      setFavorite: "Add filter to favorites",
      unsetFavorite: "Remove filter from favorites",
      clear: "Clear filter",
      restore: "Restore filter",
      form: {
        name: {
          label: "Name",
          placeholder: "Filter name",
          required: "Filter name is required.",
        },
        isFavorite: {
          label: "Favorite",
          placeholder: "Include filter in favorites",
        },
      },
      create: {
        title: "Save log filter",
      },
      edit: {
        title: "Edit log filter",
        tooltip: "Edit filter",
      },
      delete: {
        confirm: "Do you confirm the deletion of filter <1>{{name}}</1>?",
      },
      list: {
        title: "Log Filters",
        column: {
          name: "Name",
        },
        apply: "Apply filter",
      },
    },
    inlineFilter: {
      filterOn: "Filter on {{field}}",
      field: {
        actor: "this actor",
        actorType: "this actor's type",
        actorRef: "this actor's ref.",
        actorName: "this actor's name",
        actorExtraField: "this actor's {{field}}",
        actionType: "this action type",
        actionCategory: "this action category",
        resource: "this resource",
        resourceType: "this resource's type",
        resourceRef: "this resource's ref.",
        resourceName: "this resource's name",
        resourceExtraField: "this resource's {{field}}",
        tag: "this tag",
        tagType: "this tag's type",
        tagName: "this tag's name",
        tagRef: "this tag's ref.",
        attachmentType: "this attachment's type",
        attachmentMimeType: "this MIME type",
        attachmentName: "this attachment's name",
        entity: "this entity",
        sourceField: "this {{field}}",
        detailField: "this {{field}}",
      },
    },
  },
  permission: {
    tab: {
      general: "General",
      permissions: "Permissions",
      roles: "Roles",
    },
    read: "Read",
    write: "Write",
    superadmin: "Superadmin (all permissions)",
    management: "Management",
    repositories: "Repositories",
    users: "Users",
    apikeys: "API Keys",
    logs: "Logs",
    allRepos: "All repositories",
    entities: "Entities",
    summary: {
      read: "read",
      write: "write",
      readwrite: "rw",
      partial: "partial",
      superadmin: "Superadmin",
      none: "none",
    },
  },
  role: {
    section: {
      overall: "Overall",
      administration: "Administration",
      logs: "Logs",
    },
    logs: {
      tab: {
        all: "All repositories",
        per: "Per repository",
      },
      all: {
        intro: "Every repository, including future ones.",
      },
      per: {
        intro: "Selected repositories only, on top of “All repositories”.",
        allLogRolesAlert:
          "The <b>Log Reader</b> and <b>Log Writer</b> roles are already granted on every repository, in the <b>All repositories</b> tab.",
      },
    },
    repo: {
      add: "Add a repository…",
      empty: "No repository-specific role.",
    },
    lock: {
      via: "Via {{role}}",
      viaAll: "Via “All repositories”",
      help: {
        included:
          "Already granted by <b>{{role}}</b>, which includes all of this role's permissions.",
        all: "Already granted on every repository, in the <b>All repositories</b> tab.",
      },
    },
    admin: {
      repoAlert:
        "The <b>Admin</b> role already grants every permission on every repository.",
    },
    perm: {
      read: "Read",
      write: "Write",
      users: "Users",
      apikeys: "API keys",
      repos: "Repositories",
      logs: "Logs",
      logsPartial: "Logs (selected entities)",
    },
    partial: {
      switch: "Partial reading",
      required: "Select at least one entity",
      blockedAll:
        "Not available: Log Reader is already granted on all repositories",
    },
    roles: {
      admin: {
        name: "Admin",
        description: "Every permission: administration and all repositories.",
      },
      config_viewer: {
        name: "Configuration Viewer",
        description: "Read-only access to the configuration (not to the logs).",
      },
      user_manager: {
        name: "User Manager",
        description: "Users and their roles.",
      },
      apikey_manager: {
        name: "API Key Manager",
        description: "API keys and their roles.",
      },
      repo_manager: {
        name: "Repository Manager",
        description: "Repositories and their log i18n profiles.",
      },
      log_reader: {
        name: "Log Reader",
        description: "Access to all logs.",
      },
      log_reader_partial: {
        name: "Log Reader",
        description: "Access to logs of selected entities only.",
      },
      log_writer: {
        name: "Log Writer",
        description: "Log submission.",
      },
    },
  },
  common: {
    name: "Name",
    id: "ID",
    type: "Type",
    mimeType: "MIME type",
    ref: "Reference",
    category: "Category",
    status: "Status",
    createdAt: "Created at",
    updatedAt: "Updated at",
    copy: "Copy",
    copied: "Copied !",
    enabled: "Enabled",
    disabled: "Disabled",
    readonly: "Read-only",
    save: "Save",
    cancel: "Cancel",
    confirm: "Confirm",
    submit: "Submit",
    delete: "Delete",
    close: "Close",
    clear: "Clear",
    ok: "Ok",
    loading: "Loading...",
    noData: "No data",
    notCurrentlyAvailable: "Not currently available",
    unexpectedError: "An error occurred",
    send: "Send",
    scrollToTop: "Scroll to top",
    moreDetails: "More details",
    lessDetails: "Less details",
    chooseAValue: "Choose a value",
    noResults: "No results",
    search: "Search",
    typeToSearch: "Type to search...",
    searchInProgress: "Searching...",
    yes: "Yes",
    no: "No",
    passwordForm: {
      password: {
        label: "Password",
        placeholder: "Password",
        required: "Password is required.",
        tooShort: "Password must be at least {{min}} characters long.",
      },
      passwordConfirmation: {
        label: "Password confirmation",
        placeholder: "Password confirmation",
        doesNotMatch: "Passwords do not match.",
      },
    },
    CustomMultiSelect: {
      filterFields: "Filter",
    },
    error: {
      error: "Error",
      details: "Error: {{error}}",
      unexpected: "An unexpected error occurred.",
      401: "Authentication error",
      403: "Error: Permission denied",
    },
  },
  resource: {
    list: {
      search: "Search",
      delete: "Delete",
    },
    edit: {
      save: "Save",
      cancel: "Cancel",
    },
    delete: {
      confirm: {
        title: "Confirm deletion",
      },
    },
  },
  accountSettings: {
    title: "Account Settings",
    tab: {
      general: "General",
      password: "Password",
    },
    form: {
      lang: {
        label: "Language",
      },
    },
  },
  logout: {
    title: "Confirm logout",
    confirm: "Do you really want to log out?",
    expiration: "Your session has expired, you need to log in again.",
  },
  login: {
    title: "Login",
    welcome: "Welcome to Auditize",
    form: {
      email: {
        label: "Email",
        placeholder: "Your email",
        invalid: "Invalid email",
      },
      password: {
        label: "Password",
        placeholder: "Your password",
      },
    },
    signIn: "Login",
    invalidCredentials: "Invalid email or password. Please try again.",
  },
  forgotPassword: {
    link: "I forgot my password",
    title: "Ask for a password reset",
    description: "Enter your email address to receive a password reset link.",
    emailSent:
      "A password reset link has been sent to your email address (if your email address is correct).",
    form: {
      email: {
        label: "Email",
        placeholder: "Your email",
        invalid: "Invalid email",
      },
    },
  },
  passwordSetup: {
    form: {
      firstName: {
        label: "First Name",
      },
      lastName: {
        label: "Last Name",
      },
      email: {
        label: "Email",
      },
    },
    accountSetup: {
      title: "Set up your account",
      success: "The setup of your user account is now complete.",
    },
    passwordReset: {
      title: "Reset your Auditize password",
      success: "Your password has been successfully updated.",
    },
    loginLink: "You can now log in by <1>clicking on this link</1>.",
    documentTitle: "Password Change",
  },
  about: {
    title: "About",
    auditizeVersion: "Auditize version {{version}}",
  },
};
