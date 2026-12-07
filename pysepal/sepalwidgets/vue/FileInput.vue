<template>
  <v-row class="d-flex align-center mx-2 pysepal-file-input-root">
    <v-menu
      ref="fileMenu"
      v-model="showFileMenu"
      :min-width="500"
      :max-width="500"
      :close-on-content-click="false"
      offset-y
      bottom
      :nudge-bottom="10"
      eager
    >
      <template v-slot:activator="{ on }">
        <v-btn v-on="on" color="primary" class="mr-2 pysepal-file-input-btn">
          <v-icon left small>fa-solid fa-search</v-icon>
          <span class="pysepal-file-input-label">{{ label }}</span>
        </v-btn>
      </template>

      <v-card class="pt-2">
        <!-- Search field. Wrapped: a card's first child takes the card's top corners -->
        <div class="px-4 pt-1 pb-3">
          <v-text-field
            ref="searchField"
            v-model="searchQuery"
            placeholder="Search files"
            solo
            flat
            dense
            hide-details
            clearable
            @click:clear="searchQuery = ''"
            @keydown="handleKeydown"
            @paste="onSearchPaste"
            class="pysepal-file-input-search"
          >
            <template v-slot:prepend-inner>
              <v-icon x-small class="mr-2">fa-solid fa-filter</v-icon>
            </template>
          </v-text-field>
        </div>

        <!-- Breadcrumb, as SEPAL's: the house, then as many of the last folders
             as fit; the folders above them gather behind "…", which lists them -->
        <nav ref="crumbs" class="px-4 pb-2 pysepal-file-input-crumbs">
          <span class="pysepal-file-input-crumbs__fixed">
            <span
              v-if="!homeItem.disabled"
              class="pysepal-file-input-crumbs__link"
              role="link"
              tabindex="0"
              :title="homeItem.tooltip"
              @click="navigateToPath(homeItem.path)"
              @keydown.enter="navigateToPath(homeItem.path)"
            >
              <v-icon small>fa-solid fa-home</v-icon>
            </span>
            <v-icon v-else small :title="homeItem.tooltip"
              >fa-solid fa-home</v-icon
            >
            <v-icon x-small class="pysepal-file-input-crumbs__separator">
              fa-solid fa-chevron-right
            </v-icon>
          </span>
          <span
            v-if="hiddenCrumbs.length"
            class="pysepal-file-input-crumbs__fixed"
          >
            <v-menu
              v-model="hiddenCrumbsOpen"
              offset-y
              open-on-hover
              :close-delay="200"
            >
              <template v-slot:activator="{ on, attrs }">
                <!-- A hover menu binds no click: Enter and Space open it here -->
                <v-btn
                  icon
                  x-small
                  v-bind="attrs"
                  v-on="on"
                  @click="hiddenCrumbsOpen = true"
                  :aria-label="hiddenCrumbs.length + ' folders above'"
                >
                  <v-icon x-small>fa-solid fa-ellipsis</v-icon>
                </v-btn>
              </template>
              <v-list dense color="menu">
                <v-list-item
                  v-for="item in hiddenCrumbs"
                  :key="item.path"
                  class="pysepal-file-input-item"
                  @click="navigateToPath(item.path)"
                >
                  <v-list-item-icon class="mr-3">
                    <v-icon small class="pysepal-file-input-folder">
                      fa-solid fa-folder-open
                    </v-icon>
                  </v-list-item-icon>
                  <v-list-item-title>{{ item.text }}</v-list-item-title>
                </v-list-item>
              </v-list>
            </v-menu>
          </span>
          <span
            v-for="(item, index) in shownCrumbs"
            :key="item.path"
            class="pysepal-file-input-crumbs__segment"
          >
            <v-icon
              v-if="index || hiddenCrumbs.length"
              x-small
              class="pysepal-file-input-crumbs__separator"
            >
              fa-solid fa-chevron-right
            </v-icon>
            <span
              v-if="item.disabled"
              class="pysepal-file-input-crumbs__name"
              aria-current="page"
              :title="crumbCut ? item.text : null"
              >{{ item.text }}</span
            >
            <span
              v-else
              class="pysepal-file-input-crumbs__name pysepal-file-input-crumbs__link"
              role="link"
              tabindex="0"
              @click="navigateToPath(item.path)"
              @keydown.enter="navigateToPath(item.path)"
              >{{ item.text }}</span
            >
          </span>
        </nav>

        <!-- A fixed height: the bar and the list change, the menu does not -->
        <div class="pysepal-file-input-progress">
          <v-progress-linear
            v-if="loading"
            indeterminate
            background-color="menu"
          />
        </div>

        <!-- File list -->
        <v-list
          ref="fileList"
          color="menu"
          flat
          dense
          :height="250"
          style="overflow: auto"
        >
          <div v-if="filteredItems.length">
            <v-list-item
              v-for="(item, index) in filteredItems"
              :key="item.path"
              :input-value="isSelected(item)"
              color="primary"
              @click="!isKeyboardNavigation && onFileSelect(item)"
              class="pysepal-file-input-item"
              :class="{
                'pysepal-file-input-item--active': selectedIndex === index,
              }"
              :style="getItemStyle(index)"
            >
              <v-list-item-action>
                <v-icon
                  :color="getIconColor(item)"
                  :class="{
                    'pysepal-file-input-folder': item.type === 'directory',
                  }"
                >
                  {{ getIconName(item) }}
                </v-icon>
              </v-list-item-action>
              <v-list-item-content>
                <v-list-item-title
                  :class="{
                    'pysepal-file-input-item__title--active':
                      selectedIndex === index,
                  }"
                  :style="getTitleStyle(index)"
                >
                  {{ item.name }}
                </v-list-item-title>
              </v-list-item-content>
              <v-list-item-action-text class="ml-1" v-if="item.type === 'file'">
                {{ formatFileSize(item.size) }}
              </v-list-item-action-text>
              <!-- A folder row opens the folder, so a folder is selected with its check only -->
              <span
                v-if="isCheckable(item)"
                class="pysepal-file-input-check ml-2"
                :class="{
                  'pysepal-file-input-check--on primary--text':
                    isSelected(item),
                }"
                :title="isSelected(item) ? 'Deselect' : 'Select'"
                @click.stop="toggleFile(fullPath(item))"
                @mousedown.stop
              >
                <v-icon small :color="isSelected(item) ? 'primary' : undefined">
                  fa-solid fa-check
                </v-icon>
              </span>
            </v-list-item>
          </div>

          <!-- No files message -->
          <v-list-item v-if="!filteredItems.length">
            <v-list-item-content class="text-center">
              <v-list-item-title
                :class="
                  pathError ? 'error--text text-wrap' : 'font-italic text-grey'
                "
              >
                {{
                  pathError
                    ? pathError
                    : searchQuery
                    ? 'No files matching "' + searchQuery + '"'
                    : getEmptyMsg()
                }}
              </v-list-item-title>
            </v-list-item-content>
          </v-list-item>
        </v-list>
      </v-card>
    </v-menu>

    <v-text-field
      v-if="!multiple"
      ref="valueField"
      v-model="value"
      readonly
      label="Selected file"
      class="ml-2 pysepal-file-input-field pysepal-file-input-value"
      @click="showFileMenu = true"
      :error-messages="getErrorMessages"
    >
      <template v-slot:append>
        <v-btn
          v-if="value"
          icon
          small
          :color="copied === null ? 'primary' : copied ? 'success' : 'error'"
          :title="
            copied === null ? 'Copy the path' : copied ? 'Copied' : 'Not copied'
          "
          @click.stop="copyPath"
        >
          <v-icon small>
            {{
              copied === null
                ? "fa-regular fa-copy"
                : copied
                ? "fa-solid fa-circle-check"
                : "fa-solid fa-circle-xmark"
            }}
          </v-icon>
        </v-btn>
        <v-btn v-if="clearable" icon small color="primary" @click.stop="reset">
          <v-icon small>fa-solid fa-times</v-icon>
        </v-btn>
        <v-btn icon small color="primary" @click.stop="reloadFiles">
          <v-icon small>fa-solid fa-sync-alt</v-icon>
        </v-btn>
      </template>
    </v-text-field>

    <!-- The whole path, one folder a row as SEPAL's, where the field cuts it.
         Mounted only then: Vuetify 2 leaves its listeners on an activator it
         is moved off, and binds the hover only if enabled at mount. -->
    <v-tooltip
      v-if="!multiple && valueCut"
      bottom
      :activator="valueInput"
      content-class="pysepal-file-input-path-tip"
      :open-delay="300"
    >
      <span class="pysepal-file-input-path">
        <span
          v-for="(name, level) in valueFolders"
          :key="level"
          :style="{ paddingLeft: level * 0.75 + 'em' }"
          >/{{ name }}</span
        >
      </span>
    </v-tooltip>

    <!-- One count chip; its menu lists the selected paths, a click removes one -->
    <v-select
      v-if="multiple"
      :value="selectedPaths"
      :items="selectedPaths"
      multiple
      label="Selected files"
      no-data-text="No file selected"
      class="ml-2 pysepal-file-input-field"
      :menu-props="{ offsetY: true, closeOnContentClick: false }"
      :error-messages="getErrorMessages"
      @change="setSelection"
    >
      <template v-slot:selection="{ index }">
        <v-chip v-if="index === 0" small color="primary">
          {{ countLabel }}
        </v-chip>
      </template>
      <template v-slot:item="{ item }">
        <v-list-item-content>
          <v-list-item-title :title="item">{{ item }}</v-list-item-title>
        </v-list-item-content>
        <v-list-item-action>
          <v-icon small title="Remove">fa-solid fa-times</v-icon>
        </v-list-item-action>
      </template>
      <template v-slot:append>
        <v-btn
          v-if="clearable"
          icon
          small
          color="primary"
          @click.stop="reset"
          @mousedown.stop
          @mouseup.stop
        >
          <v-icon small>fa-solid fa-times</v-icon>
        </v-btn>
        <v-btn
          icon
          small
          color="primary"
          @click.stop="reloadFiles"
          @mousedown.stop
          @mouseup.stop
        >
          <v-icon small>fa-solid fa-sync-alt</v-icon>
        </v-btn>
      </template>
    </v-select>
  </v-row>
</template>

<script>
export default {
  name: "FileInput",

  props: {
    file_list: {
      type: Array,
      default: () => [],
    },
    current_folder: {
      type: String,
      default: "/",
    },
    loading: {
      type: Boolean,
      default: false,
    },
    label: {
      type: String,
      default: "Select File",
    },
    value: {
      type: [String, Array],
      default: "",
    },
    multiple: {
      type: Boolean,
      default: false,
    },
    select_folders: {
      type: Boolean,
      default: false,
    },
    clearable: {
      type: Boolean,
      default: false,
    },
    root: {
      type: String,
      default: "/",
    },
    reload_files: {
      type: Number,
      default: 0,
    },
    reset_prop: {
      type: Number,
      default: 0,
    },
    base_path: {
      type: String,
      default: "",
    },
    extensions: {
      type: Array,
      default: () => [],
    },
    error_messages: {
      type: Array,
      default: [],
    },
    found_path: {
      type: String,
      default: "",
    },
    path_error: {
      type: String,
      default: "",
    },
  },

  data() {
    return {
      showFileMenu: false,
      searchQuery: "",
      selectedIndex: null,
      isKeyboardNavigation: false,
      enteredFolderAt: 0,
      // The folder to highlight once its parent is listed: the one just left.
      returnTo: null,
      crumbMax: null,
      crumbCut: false,
      hiddenCrumbsOpen: false,
      // The path last sent to Python to find, and the one path_error is about.
      sentPath: null,
      errorPath: null,
      valueInput: null,
      valueCut: false,
      // null, or whether the last copy worked while its icon says so.
      copied: null,
    };
  },

  computed: {
    // Get items to display (exclude parent ".." item) and apply search filter
    filteredItems() {
      const items = this.file_list.filter((item) => item.name !== "..");

      if (!this.searchQuery) {
        return items;
      }

      return items.filter((item) =>
        item.name.toLowerCase().includes(this.searchQuery.toLowerCase())
      );
    },

    // Build breadcrumb items from current path
    breadcrumbItems() {
      const rootPath = this.normalizePath(this.root);
      const currentPath = this.normalizePath(this.current_folder);

      // For remote servers, root is empty string
      const isRemote = rootPath === "";

      const items = [
        {
          text: "Home",
          path: rootPath,
          disabled: currentPath === rootPath,
          isHome: true,
          tooltip: isRemote ? "/home/sepal-user/" : rootPath,
        },
      ];

      // Only add additional breadcrumbs if we're deeper than root
      if (currentPath !== rootPath) {
        // For remote: currentPath might be "folder1/folder2", root is ""
        // For local: currentPath might be "/home/user/folder1", root is "/home/user"
        let relativePath;

        if (isRemote) {
          // For remote, currentPath is already relative to root
          relativePath = currentPath;
        } else {
          // For local, check if current is within root
          if (currentPath.startsWith(rootPath)) {
            relativePath = currentPath.slice(rootPath.length);
            // Remove leading slash if present
            if (relativePath.startsWith("/")) {
              relativePath = relativePath.slice(1);
            }
          } else {
            // Not within root, just show home
            relativePath = "";
          }
        }

        // Split and build breadcrumb items
        if (relativePath) {
          const parts = relativePath.split("/").filter((p) => p);
          let buildPath = rootPath;

          parts.forEach((part, index) => {
            if (isRemote) {
              // For remote: build path without leading slash
              buildPath = buildPath === "" ? part : `${buildPath}/${part}`;
            } else {
              // For local: build path with proper slashes
              buildPath =
                buildPath === "/" ? `/${part}` : `${buildPath}/${part}`;
            }

            items.push({
              text: part,
              path: buildPath,
              disabled: index === parts.length - 1, // Current folder is disabled
              isHome: false,
            });
          });
        }
      }

      return items;
    },

    valueFolders() {
      return this.multiple
        ? []
        : String(this.value || "")
            .split("/")
            .filter(Boolean);
    },

    homeItem() {
      return this.breadcrumbItems[0];
    },

    // The last folders of the path that fit (all of them until fitted).
    shownCrumbs() {
      const path = this.breadcrumbItems.slice(1);
      return this.crumbMax === null
        ? path
        : path.slice(Math.max(0, path.length - this.crumbMax));
    },

    hiddenCrumbs() {
      const path = this.breadcrumbItems.slice(1);
      return path.slice(0, path.length - this.shownCrumbs.length);
    },

    getErrorMessages() {
      return this.error_messages;
    },

    // Shown while the search holds the path it is about. The browser never
    // clears path_error: its clear could reach Python after the next find
    // and wipe that find's error.
    pathError() {
      const query = (this.searchQuery || "").trim();
      return this.path_error && query === this.errorPath ? this.path_error : "";
    },

    selectedPaths() {
      return this.multiple && Array.isArray(this.value) ? this.value : [];
    },

    countLabel() {
      const count = this.selectedPaths.length;
      if (!count) return "";
      const [one, many] = this.select_folders
        ? ["item", "items"]
        : ["file", "files"];
      return count === 1 ? `1 ${one}` : `${count} ${many}`;
    },
  },

  watch: {
    value() {
      this.copied = null;
      this.$nextTick(this.measureValue);
    },

    // The value field is a new element after each switch.
    multiple() {
      this.valueCut = false;
      this.$nextTick(this.bindValueInput);
    },

    path_error() {
      this.errorPath = this.sentPath;
    },

    breadcrumbItems() {
      this.refitCrumbs();
    },

    searchQuery() {
      // Auto-select first item when searching
      if (this.searchQuery && this.filteredItems.length > 0) {
        this.selectedIndex = 0;
        this.scrollToSelected();
      } else {
        this.selectedIndex = null;
      }
    },

    filteredItems() {
      // Reset selection when the list changes (e.g., navigating to a new folder)
      // But keep selection if we're just filtering with search
      if (!this.searchQuery) {
        this.selectedIndex = null;
      }
    },

    // Cleared once shown, so the same path pasted again is shown again.
    found_path(path) {
      if (!path) return;
      this.found_path = "";
      this.showFound(path);
    },

    // After filteredItems, which clears the highlight of a new listing.
    file_list() {
      this.highlightReturn();
    },

    showFileMenu(isOpen) {
      if (isOpen) {
        // Focus and select search field when menu opens
        this.focusSearchField();
      } else {
        // Clear search when menu closes
        this.searchQuery = "";
        this.selectedIndex = null;
      }
      this.isKeyboardNavigation = false;
    },
  },

  mounted() {
    // Vuetify puts an open menu 2 above the highest of this floor, the layer
    // it opens from (a MapApp panel is 160) and any open menu or dialog. A
    // floor at the task pill's 170 opens it over the pill, and still above a
    // dialog it sits in.
    this.$refs.fileMenu.stackMinZIndex = 170;

    // A menu that opens, or a wider one, may hold more of the path; a wider
    // field may no longer cut the value.
    this.resizeObserver = new ResizeObserver((entries) =>
      entries.forEach(({ target }) =>
        target === this.valueInput ? this.measureValue() : this.refitCrumbs()
      )
    );
    this.resizeObserver.observe(this.$refs.crumbs);
    this.bindValueInput();
  },

  beforeDestroy() {
    this.resizeObserver.disconnect();
    clearTimeout(this.copiedTimeout);
  },

  methods: {
    // "…" and its menu unmount until refitted. A menu unmounted open never
    // reports it closed, and the next one would mount open.
    refitCrumbs() {
      this.hiddenCrumbsOpen = false;
      this.crumbMax = null;
      this.$nextTick(this.fitCrumbs);
    },

    // One folder gathers behind "…" at a time until no name is cut. Each pass
    // runs before the browser paints, so only the fitted path is ever seen.
    // Only the last folder, kept whatever its length, may stay cut.
    fitCrumbs() {
      const row = this.$refs.crumbs;
      // A closed menu is not laid out: nothing to measure until it opens.
      if (!row || !row.clientWidth) return;
      const cut = [
        ...row.querySelectorAll(".pysepal-file-input-crumbs__name"),
      ].some((name) => name.scrollWidth > name.clientWidth);
      if (cut && this.shownCrumbs.length > 1) {
        this.crumbMax = this.shownCrumbs.length - 1;
        this.$nextTick(this.fitCrumbs);
      } else {
        this.crumbCut = cut;
      }
    },

    normalizePath(path) {
      // Handle empty string (remote root) and null/undefined
      if (path === null || path === undefined) {
        return "/";
      }
      // Empty string is valid for remote servers
      if (path === "") {
        return "";
      }
      // Remove trailing slash except for root "/"
      if (path !== "/" && path.endsWith("/")) {
        return path.slice(0, -1);
      }
      return path;
    },

    focusSearchField() {
      const attemptFocus = () => {
        const field = this.$refs.searchField;
        if (!field) {
          return false;
        }

        if (typeof field.focus === "function") {
          field.focus();
        }

        // The menu shows its content a frame after it opens; until then focus()
        // does nothing, so only a focused input counts.
        const input = field.$el?.querySelector("input");
        if (input) {
          input.focus();
          input.select();
        }

        return !!input && document.activeElement === input;
      };

      this.$nextTick(() => {
        let tries = 0;

        const schedule = () => {
          if (attemptFocus()) {
            return;
          }
          tries += 1;
          if (tries < 6) {
            setTimeout(schedule, 60);
          }
        };

        schedule();
      });
    },

    reloadFiles() {
      this.reload_files += 1;
    },

    getEmptyMsg() {
      return this.extensions.length
        ? `No files with extensions ${this.extensions.join(", ")}`
        : "No files available";
    },

    measureValue() {
      const input = this.valueInput;
      this.valueCut = !!input && input.scrollWidth > input.clientWidth;
    },

    bindValueInput() {
      if (this.valueInput) this.resizeObserver.unobserve(this.valueInput);
      this.valueInput = this.$refs.valueField?.$refs.input || null;
      if (this.valueInput) this.resizeObserver.observe(this.valueInput);
      this.measureValue();
    },

    // The clipboard API needs a secure context: plain http other than
    // localhost, or a frame without clipboard-write, falls back to the older
    // copy command. Its textarea goes in the component, where the focus trap
    // of a dialog around it leaves it the focus the command needs.
    async copyPath() {
      const path = this.value;
      let copied;
      try {
        await navigator.clipboard.writeText(path);
        copied = true;
      } catch (error) {
        const focused = document.activeElement;
        const area = document.createElement("textarea");
        area.value = path;
        area.readOnly = true;
        area.style.position = "fixed";
        area.style.opacity = "0";
        this.$el.appendChild(area);
        try {
          area.focus();
          area.select();
          copied = document.execCommand("copy");
        } catch (error) {
          copied = false;
        } finally {
          area.remove();
          focused?.focus?.();
        }
      }
      if (path !== this.value) return;
      this.copied = copied;
      clearTimeout(this.copiedTimeout);
      this.copiedTimeout = setTimeout(() => (this.copied = null), 1000);
    },

    reset() {
      this.value = this.multiple ? [] : "";
      this.error_messages = [];
      this.reset_prop += 1;
    },

    // Python finds a pasted path and sends it back in found_path, or says why
    // not in path_error and the path stays in the search box to edit. Other
    // text only filters.
    onSearchPaste(event) {
      const text = (event.clipboardData?.getData("text") || "").trim();
      if (!text.includes("/")) return;
      event.preventDefault();
      this.searchQuery = text;
      this.lookUp(text);
    },

    lookUp(path) {
      this.sentPath = path;
      this.find_path(path);
    },

    // Its folder is open: search its name there and highlight it, for Enter to
    // pick. The highlight waits for the search's own, on the first match.
    showFound(path) {
      const target = this.normalizePath(path);
      if (target === this.normalizePath(this.current_folder)) {
        this.searchQuery = "";
        return;
      }
      this.searchQuery = target.split("/").pop();
      this.$nextTick(() => this.highlight(target));
    },

    highlight(path) {
      const index = this.filteredItems.findIndex(
        (item) => this.normalizePath(item.path) === path
      );
      if (index >= 0) {
        this.selectedIndex = index;
        this.scrollToSelected();
      }
    },

    // The folder right under `target` on the way down to `current`, or null
    // when `target` is not above `current`.
    childOnTheWay(target, current) {
      const prefix =
        target === "" || target.endsWith("/") ? target : target + "/";
      if (current === target || !current.startsWith(prefix)) return null;
      return prefix + current.slice(prefix.length).split("/")[0];
    },

    // Back in a folder, the one just left is highlighted, as in a file manager.
    highlightReturn() {
      const returnTo = this.returnTo;
      this.returnTo = null;
      if (returnTo !== null) this.highlight(returnTo);
    },

    navigateToPath(path) {
      const targetPath = this.normalizePath(path);
      const currentPath = this.normalizePath(this.current_folder);
      this.returnTo = this.childOnTheWay(targetPath, currentPath);

      if (targetPath !== currentPath) {
        this.current_folder = targetPath;
        // Clear search and selection
        this.searchQuery = "";
        this.selectedIndex = null;
        // Refocus search field after navigation
        this.focusSearchField();
      } else if (this.current_folder !== targetPath) {
        this.current_folder = targetPath;
      }
    },

    navigateToParent() {
      const rootPath = this.normalizePath(this.root);
      const currentPath = this.normalizePath(this.current_folder);
      const isRemote = rootPath === "";

      if (currentPath === rootPath) {
        return;
      }

      const lastSlash = currentPath.lastIndexOf("/");
      let parentPath;

      if (isRemote) {
        // For remote: "" is root, "folder" goes to "", "folder/sub" goes to "folder"
        if (lastSlash === -1) {
          // No slash found, we're at a top-level folder, go to root
          parentPath = "";
        } else {
          // Go to parent folder
          parentPath = currentPath.slice(0, lastSlash);
        }
      } else {
        // For local: normal path handling
        parentPath = lastSlash > 0 ? currentPath.slice(0, lastSlash) : "/";

        // Ensure we don't go above root
        if (!parentPath.startsWith(rootPath)) {
          parentPath = rootPath;
        }
      }

      this.navigateToPath(parentPath);
    },

    onFileSelect(item) {
      if (item.type === "directory") {
        // Navigate to folder
        this.returnTo = null;
        this.current_folder = item.path;
        this.enteredFolderAt = Date.now();
        // Clear search and selection, refocus
        this.searchQuery = "";
        this.selectedIndex = null;
        this.focusSearchField();
      } else if (this.multiple) {
        // The second click of a double click on a folder can land on the
        // listing that replaced it; it must not pick a file there.
        const recent = Date.now() - this.enteredFolderAt < 400;
        if (recent && !this.isKeyboardNavigation) return;
        this.toggleFile(this.fullPath(item));
      } else {
        // File selected - set value and close menu
        this.value = this.fullPath(item);
        this.showFileMenu = false;
      }
    },

    fullPath(item) {
      return this.base_path ? this.base_path + "/" + item.path : item.path;
    },

    isCheckable(item) {
      if (!this.multiple) return false;
      if (item.type === "file") return true;
      return this.select_folders && item.name !== "..";
    },

    isSelected(item) {
      return (
        this.isCheckable(item) &&
        this.selectedPaths.includes(this.fullPath(item))
      );
    },

    // Assign a new array: Python only sees a replaced value, not a mutated one.
    setSelection(paths) {
      this.value = [...paths];
    },

    toggleFile(path) {
      this.setSelection(
        this.selectedPaths.includes(path)
          ? this.selectedPaths.filter((p) => p !== path)
          : [...this.selectedPaths, path]
      );
    },

    getItemStyle(index) {
      if (this.selectedIndex === index) {
        return {
          backgroundColor: "rgba(25, 118, 210, 0.16)",
          borderLeft: "3px solid var(--v-primary-base, #1976d2)",
        };
      }
      return {};
    },

    getTitleStyle(index) {
      if (this.selectedIndex === index) {
        return {
          fontWeight: 600,
          color: "var(--v-primary-base, #1976d2)",
        };
      }
      return {};
    },

    handleKeydown(event) {
      const maxIndex = this.filteredItems.length - 1;

      switch (event.key) {
        case "ArrowDown":
          event.preventDefault();
          if (this.selectedIndex === null) {
            this.selectedIndex = 0;
          } else if (this.selectedIndex < maxIndex) {
            this.selectedIndex++;
          }
          this.scrollToSelected();
          break;
        case "ArrowUp":
          event.preventDefault();
          if (this.selectedIndex === null) {
            this.selectedIndex = 0;
          } else if (this.selectedIndex > 0) {
            this.selectedIndex--;
          }
          this.scrollToSelected();
          break;
        case "ArrowLeft":
          event.preventDefault();
          this.navigateToParent();
          break;
        case "ArrowRight":
          event.preventDefault();
          if (!this.filteredItems.length) {
            break;
          }
          if (this.selectedIndex === null) {
            this.selectedIndex = 0;
            this.scrollToSelected();
            break;
          }
          const selectedItem = this.filteredItems[this.selectedIndex];
          if (selectedItem && selectedItem.type === "directory") {
            this.isKeyboardNavigation = true;
            this.onFileSelect(selectedItem);
            setTimeout(() => {
              this.isKeyboardNavigation = false;
            }, 100);
          }
          break;
        case "Enter":
          event.preventDefault();
          if ((this.searchQuery || "").includes("/")) {
            this.lookUp(this.searchQuery.trim());
          } else if (
            this.filteredItems.length > 0 &&
            this.selectedIndex !== null
          ) {
            this.isKeyboardNavigation = true;
            this.onFileSelect(this.filteredItems[this.selectedIndex]);
            setTimeout(() => {
              this.isKeyboardNavigation = false;
            }, 100);
          }
          break;
      }
    },

    scrollToSelected() {
      this.$nextTick(() => {
        const listEl = this.$refs.fileList?.$el;
        if (listEl) {
          const selectedItem = listEl.querySelector(
            ".pysepal-file-input-item--active"
          );
          if (selectedItem) {
            selectedItem.scrollIntoView({
              block: "nearest",
              behavior: "smooth",
            });
          }
        }
      });
    },

    getFileMetadata(item) {
      const fileMetadata = {
        "": { color: null, icon: "fa-solid fa-folder-open" },
        ".csv": { color: "secondary_contrast", icon: "fa-solid fa-table" },
        ".txt": { color: "secondary_contrast", icon: "fa-solid fa-table" },
        ".tif": { color: "secondary_contrast", icon: "fa-regular fa-image" },
        ".tiff": { color: "secondary_contrast", icon: "fa-regular fa-image" },
        ".png": { color: "secondary_contrast", icon: "fa-regular fa-image" },
        ".vrt": { color: "secondary_contrast", icon: "fa-regular fa-image" },
        ".shp": {
          color: "secondary_contrast",
          icon: "fa-solid fa-vector-square",
        },
        ".ipynb": { color: "green", icon: "fa-regular fa-file-code" },
        ".py": { color: "secondary_contrast", icon: "fa-regular fa-file-code" },
        ".json": {
          color: "secondary_contrast",
          icon: "fa-regular fa-file-code",
        },
        ".geojson": {
          color: "secondary_contrast",
          icon: "fa-solid fa-vector-square",
        },
        ".gpkg": {
          color: "secondary_contrast",
          icon: "fa-solid fa-vector-square",
        },
        ".pdf": { color: "secondary_contrast", icon: "fa-regular fa-file-pdf" },
        ".zip": {
          color: "secondary_contrast",
          icon: "fa-regular fa-file-archive",
        },
        ".log": { color: "secondary_contrast", icon: "fa-regular fa-file-alt" },
        DEFAULT: { color: "anchor", icon: "fa-regular fa-file" },
      };

      if (item.type === "directory") {
        return fileMetadata[""];
      }

      const ext = item.name.slice(item.name.lastIndexOf(".")).toLowerCase();
      return fileMetadata[ext] || fileMetadata["DEFAULT"];
    },

    getIconName(item) {
      return this.getFileMetadata(item).icon;
    },

    getIconColor(item) {
      return this.getFileMetadata(item).color;
    },

    formatFileSize(bytes) {
      if (!bytes) return "";
      const units = ["B", "KB", "MB", "GB"];
      let size = bytes;
      let unit = 0;
      while (size >= 1024 && unit < units.length - 1) {
        size /= 1024;
        unit++;
      }
      return Math.round(size * 100) / 100 + " " + units[unit];
    },
  },
};
</script>

<style>
/* Not scoped: ipyvuetify drops a scoped style block from a runtime template. */
.pysepal-file-input-root {
  container-type: inline-size;
  container-name: pysepal-file-input;
  flex-wrap: nowrap;
}
@container pysepal-file-input (max-width: 450px) {
  .pysepal-file-input-label {
    display: none !important;
  }
  .pysepal-file-input-btn {
    min-width: 36px !important;
    padding: 0 8px !important;
  }
  .pysepal-file-input-btn .v-icon.v-icon--left {
    margin-right: 0 !important;
  }
}
@container pysepal-file-input (max-width: 300px) {
  .pysepal-file-input-field {
    display: none !important;
  }
}

/* Close to SEPAL's search box: a faint fill and border, rounded corners. */
.pysepal-file-input-search.v-text-field--solo {
  border-radius: 8px;
}
.pysepal-file-input-search.v-text-field--solo
  > .v-input__control
  > .v-input__slot {
  min-height: 34px;
  font-size: 14px;
  border: 1px solid transparent;
  transition: background-color 100ms ease, border-color 100ms ease;
}
.pysepal-file-input-search.theme--dark .v-input__slot {
  background: rgba(255, 255, 255, 0.06) !important;
  border-color: rgba(255, 255, 255, 0.12);
}
.pysepal-file-input-search.theme--dark .v-input__slot:hover {
  background: rgba(255, 255, 255, 0.09) !important;
  border-color: rgba(255, 255, 255, 0.24);
}
.pysepal-file-input-search.theme--dark.v-input--is-focused .v-input__slot {
  border-color: rgba(255, 255, 255, 0.32);
}
.pysepal-file-input-search.theme--light .v-input__slot {
  background: rgba(0, 0, 0, 0.04) !important;
  border-color: rgba(0, 0, 0, 0.12);
}
.pysepal-file-input-search.theme--light .v-input__slot:hover {
  background: rgba(0, 0, 0, 0.06) !important;
  border-color: rgba(0, 0, 0, 0.24);
}
.pysepal-file-input-search.theme--light.v-input--is-focused .v-input__slot {
  border-color: rgba(0, 0, 0, 0.38);
}

/* Opaque, unlike Vuetify's tooltips: the rows sit over the form below.
   Vuetify sets the 0.9 opacity inline. */
.v-tooltip__content.pysepal-file-input-path-tip {
  background: rgb(97, 97, 97);
}
.v-tooltip__content.pysepal-file-input-path-tip.menuable__content__active {
  opacity: 1 !important;
}
.pysepal-file-input-path {
  display: grid;
  justify-items: start;
  white-space: nowrap;
}

/* The value field opens the browser, like the button. */
.pysepal-file-input-value input {
  cursor: pointer;
}

.pysepal-file-input-progress {
  height: 4px;
}

/* The path never scrolls: fitCrumbs gathers what does not fit behind "…".
   The containment keeps the path from widening the menu, which would grow to
   fit it. A fixed height, as the home icon alone is shorter than a name. */
.pysepal-file-input-crumbs {
  contain: inline-size;
  display: flex;
  align-items: center;
  height: 29px;
  overflow: hidden;
  white-space: nowrap;
  font-size: 14px;
}
.pysepal-file-input-crumbs__fixed,
.pysepal-file-input-crumbs__segment {
  display: flex;
  align-items: center;
}
.pysepal-file-input-crumbs__fixed {
  flex-shrink: 0;
}
/* Without min-width: 0 a flex item never shrinks below its text. */
.pysepal-file-input-crumbs__segment,
.pysepal-file-input-crumbs__name {
  flex: 0 1 auto;
  min-width: 0;
}
.pysepal-file-input-crumbs__name {
  overflow: hidden;
  text-overflow: ellipsis;
}
.pysepal-file-input-crumbs__separator {
  margin: 0 6px;
  opacity: 0.5;
}
/* The padding makes room inside the name for an underline its overflow would
   cut; the margin takes that room back out of the row. */
.pysepal-file-input-crumbs__link {
  cursor: pointer;
  opacity: 0.7;
  text-decoration: underline dotted;
  text-underline-offset: 0.25em;
  padding-bottom: 0.35em;
  margin-bottom: -0.35em;
  transition: opacity 100ms ease;
}
.pysepal-file-input-crumbs__link:hover,
.pysepal-file-input-crumbs__link:focus-visible {
  opacity: 1;
}

/* `flat` drops Vuetify's hover overlay along with its active one. */
.pysepal-file-input-item {
  transition: background-color 120ms ease;
}
.pysepal-file-input-item:hover {
  background-color: color-mix(in srgb, currentColor 8%, transparent);
}

/* SEPAL's folder colour, its --info-color in each theme. */
.v-icon.pysepal-file-input-folder.theme--dark {
  color: hsl(202, 80%, 40%);
}
.v-icon.pysepal-file-input-folder.theme--light {
  color: hsl(202, 80%, 36%);
}

.pysepal-file-input-item--active {
  transition: background-color 120ms ease, border-left 120ms ease;
}

.pysepal-file-input-item__title--active {
  transition: color 120ms ease;
}

.pysepal-file-input-check {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  cursor: pointer;
}
/* The circle takes the text colour, so it follows the theme: primary when on */
.pysepal-file-input-check::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: currentColor;
  opacity: 0;
  transition: opacity 0.1s;
}
.pysepal-file-input-check:hover::before {
  opacity: 0.08;
}
.pysepal-file-input-check--on::before {
  opacity: 0.16;
}
.pysepal-file-input-check .v-icon {
  position: relative;
  opacity: 0.35;
  transition: transform 0.1s, opacity 0.1s;
}
.pysepal-file-input-check--on .v-icon {
  opacity: 1;
  transform: scale(1.2);
}
</style>
