"use strict";

// Application state
let currentUser = null;
let csrfToken = null;
let selectedNoteId = null;
let isBusy = false;

// Prevent overlapping browser operations
async function runExclusive(action) {
    if (isBusy) {
        return;
    }

    isBusy = true;

    const controls = document.querySelectorAll(
        "button, input, textarea"
    );

    controls.forEach(control => {
        control.disabled = true;
    });

    try {
        await action();
    } finally {
        isBusy = false;

        document.querySelectorAll("button, input, textarea")
            .forEach(control => {
                control.disabled = false;
            });
    }
}

// Display application status messages
function showStatus(message, type = "") {
    const status = document.getElementById("status-message");

    status.textContent = message;
    status.className = type;
}

// Communicate with the backend JSON API
async function apiRequest(path, method = "GET", body = null) {
    const headers = {
        "Accept": "application/json"
    };

    if (body !== null) {
        headers["Content-Type"] = "application/json";
    }

    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
        if (!csrfToken) {
            const error = new Error(
                "Security token is missing. Please log in again."
            );
            error.status = 403;
            throw error;
        }
        headers["X-CSRF-Token"] = csrfToken;
    }

    const response = await fetch(path, {
        method: method,
        headers: headers,
        credentials: "same-origin",
        mode: "same-origin",
        cache: "no-store",
        body: body !== null ? JSON.stringify(body) : undefined
    });

    let data = null;

    if (response.headers.get("Content-Type")?.includes("application/json")) {
        data = await response.json();
    }

    if (!response.ok) {
        const error = new Error(
            data?.error || `Request failed (HTTP ${response.status}).`
        );

        error.status = response.status;
        throw error;
    }

    return data;
}

// Authentication and session management

function updateInterface() {
    const isAuthenticated = currentUser !== null;
    const isAdmin = currentUser?.role === "admin";

    document.getElementById("login-section").hidden = isAuthenticated;
    document.getElementById("notes-section").hidden = !isAuthenticated;
    document.getElementById("user-controls").hidden = !isAuthenticated;
    document.getElementById("admin-section").hidden = !isAdmin;

    document.getElementById("current-user").textContent =
        isAuthenticated ? currentUser.username : "";

    // Clear private information when unauthenticated
    if (!isAuthenticated) {
        selectedNoteId = null;

        document.getElementById("notes-list").replaceChildren();
        document.getElementById("note-form").reset();
        document.getElementById("editor-heading").textContent = "Create Note";
        document.getElementById("delete-note-button").hidden = true;
    }

    // Clear administrator information when not authorized
    if (!isAdmin) {
        document.getElementById("users-list").replaceChildren();
        document.getElementById("users-table").hidden = true;
    }
}


// Establish or restore the current session
async function initializeSession() {
    try {
        const data = await apiRequest("/api/session");

        currentUser = data.user;
        csrfToken = data.csrf_token;

        updateInterface();

        if (currentUser) {
            try {
                await loadNotes();
            } catch (error) {
                await handleRequestError(error);
                return false;
            }
        }

        return true;
    } catch (error) {
        currentUser = null;
        csrfToken = null;

        updateInterface();
        showStatus("Unable to initialize the session. Please try again.", "error");

        return false;
    }
}


// Authenticate the user
async function login(event) {
    event.preventDefault();

    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    try {
        if (!csrfToken) {
            const initialized = await initializeSession();

            if (!initialized) {
                return;
            }
        }

        const data = await apiRequest("/api/login", "POST", {
            username: usernameInput.value,
            password: passwordInput.value
        });

        currentUser = data.user;

        // Replace the CSRF token after session rotation
        csrfToken = data.csrf_token;

        document.getElementById("login-form").reset();

        updateInterface();
        showStatus("Successfully logged in.", "success");

        try {
            await loadNotes();
        } catch (error) {
            await handleRequestError(error);
        }   

    } catch (error) {
        if (error.status === 401) {
            currentUser = null;
            csrfToken = null;

            updateInterface();

            showStatus(
                "Invalid username or password, or expired session.",
                "error"
            );

        } else if (error.status === 403) {
            currentUser = null;
            csrfToken = null;

            updateInterface();

            showStatus(
                "Login security validation failed. Please try again.",
                "error"
            );

        } else {
            await handleRequestError(error);
        }
    } finally {
        passwordInput.value = "";
    }
}


// Terminate the authenticated session
async function logout() {
    try {
        await apiRequest("/api/logout", "POST");

        currentUser = null;
        csrfToken = null;

        updateInterface();

        // Establish a fresh anonymous session for future login
        const initialized = await initializeSession();

        if (initialized) {
            showStatus("Successfully logged out.", "success");
        }

    } catch (error) {
        await handleRequestError(error);
    }
}


// Handle failed requests and expired sessions
async function handleRequestError(error) {
    if (error.status === 401) {
        currentUser = null;
        csrfToken = null;

        updateInterface();

        showStatus(
            "Your session has expired or is no longer valid. Please log in again.",
            "error"
        );

    } else if (error.status === 403) {
        showStatus(
            "Access denied or security validation failed.",
            "error"
        );

    } else if (error.status === 404) {
        showStatus(
            "The requested resource is unavailable.",
            "error"
        );

    } else {
        showStatus(
            error.message || "An unexpected error occurred.",
            "error"
        );
    }
}

// Private note workflows

// Retrieve and display the current user's notes
async function loadNotes() {
    const data = await apiRequest("/api/notes");
    const notesList = document.getElementById("notes-list");

    notesList.replaceChildren();

    if (data.notes.length === 0) {
        const item = document.createElement("li");
        item.textContent = "No notes available.";
        notesList.appendChild(item);
        return;
    }

    for (const note of data.notes) {
        const item = document.createElement("li");
        const button = document.createElement("button");

        button.type = "button";
        button.textContent = note.title;
        button.disabled = isBusy;

        button.addEventListener("click", () =>
            runExclusive(() => viewNote(note.id))
        );

        item.appendChild(button);
        notesList.appendChild(item);
    }
}


// Retrieve and display an individual note
async function viewNote(noteId) {
    try {
        const data = await apiRequest(
            `/api/notes/${encodeURIComponent(noteId)}`
        );

        selectedNoteId = data.note.id;

        document.getElementById("editor-heading").textContent = "Edit Note";
        document.getElementById("note-title").value = data.note.title;
        document.getElementById("note-body").value = data.note.body;
        document.getElementById("delete-note-button").hidden = false;

        showStatus("");

    } catch (error) {
        await handleRequestError(error);
    }
}


// Reset the editor for a new note
function newNote() {
    selectedNoteId = null;

    document.getElementById("note-form").reset();
    document.getElementById("editor-heading").textContent = "Create Note";
    document.getElementById("delete-note-button").hidden = true;
    document.getElementById("note-title").focus();

    showStatus("");
}


// Create or update a note
async function saveNote(event) {
    event.preventDefault();

    const title = document.getElementById("note-title").value.trim();
    const body = document.getElementById("note-body").value;

    if (!title) {
        showStatus("Please enter a note title.", "error");
        return;
    }

    try {
        const isNewNote = selectedNoteId === null;

        const path = isNewNote
            ? "/api/notes"
            : `/api/notes/${encodeURIComponent(selectedNoteId)}`;

        const method = isNewNote ? "POST" : "PATCH";

        const data = await apiRequest(path, method, {
            title: title,
            body: body
        });

        selectedNoteId = data.note.id;

        document.getElementById("editor-heading").textContent = "Edit Note";
        document.getElementById("delete-note-button").hidden = false;

        showStatus(
            isNewNote
                ? "Note created successfully."
                : "Note updated successfully.",
            "success"
        );
        await loadNotes();

    } catch (error) {
        await handleRequestError(error);
    }
}


// Delete the selected note
async function deleteNote() {
    if (selectedNoteId === null) {
        return;
    }

    if (!window.confirm("Are you sure you want to delete this note?")) {
        return;
    }

    try {
        await apiRequest(
            `/api/notes/${encodeURIComponent(selectedNoteId)}`,
            "DELETE"
        );

        newNote();

        showStatus("Note deleted successfully.", "success");

        await loadNotes();

    } catch (error) {
        await handleRequestError(error);
    }
}

// Administrator workflows

// Retrieve and display registered users
async function loadUsers() {
    if (currentUser?.role !== "admin") {
        showStatus("Administrator access is required.", "error");
        return;
    }

    try {
        const data = await apiRequest("/api/admin/users");

        const usersList = document.getElementById("users-list");
        const usersTable = document.getElementById("users-table");

        usersList.replaceChildren();

        for (const user of data.users) {
            const row = document.createElement("tr");

            const idCell = document.createElement("td");
            const usernameCell = document.createElement("td");
            const roleCell = document.createElement("td");

            idCell.textContent = user.id;
            usernameCell.textContent = user.username;
            roleCell.textContent = user.role;

            row.appendChild(idCell);
            row.appendChild(usernameCell);
            row.appendChild(roleCell);

            usersList.appendChild(row);
        }

        usersTable.hidden = false;

        showStatus("Registered users loaded successfully.", "success");

    } catch (error) {
        document.getElementById("users-list").replaceChildren();
        document.getElementById("users-table").hidden = true;

        await handleRequestError(error);
    }
}

// Event listeners and application initialization

document.addEventListener("DOMContentLoaded", async () => {

    // Authentication
    document.getElementById("login-form")
        .addEventListener("submit", event => {
            event.preventDefault();
            return runExclusive(() => login(event));
        });

    document.getElementById("logout-button")
        .addEventListener("click", () =>
            runExclusive(logout)
        );

    // Private note workflows
    document.getElementById("new-note-button")
        .addEventListener("click", () =>
            runExclusive(newNote)
        );

    document.getElementById("note-form")
        .addEventListener("submit", event => {
            event.preventDefault();
            return runExclusive(() => saveNote(event));
        });

    document.getElementById("delete-note-button")
        .addEventListener("click", () =>
            runExclusive(deleteNote)
        );

    // Administrator workflows
    document.getElementById("load-users-button")
        .addEventListener("click", () =>
            runExclusive(loadUsers)
        );

    // Initialize the application session
    await runExclusive(async () => {
        showStatus("Initializing session...");

        const initialized = await initializeSession();

        if (initialized) {
            showStatus("");
        }
    });
});