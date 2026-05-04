#include <gtk/gtk.h>
#include "C_Project.h"

// Declare a global university instance
struct university uni = {0};  // zero initialize
int student_count = 0, teacher_count = 0, admin_count = 0;
int admin_logged_in = 0; // Track if admin has logged in

// -------------------- Callback Functions ------------------------

static void on_register_clicked(GtkWidget *widget, gpointer data) {
    if (admin_logged_in) {
        admin_count += Registering_Administration(&uni, admin_count);
        return;
    }

    if (admin_count == 0 && !admin_logged_in) {
        GtkWidget *dialog = gtk_dialog_new_with_buttons("Authorization Required",
                                                         NULL,
                                                         GTK_DIALOG_MODAL,
                                                         "OK", GTK_RESPONSE_OK,
                                                         "Cancel", GTK_RESPONSE_CANCEL,
                                                         NULL);

        GtkWidget *content_area = gtk_dialog_get_content_area(GTK_DIALOG(dialog));
        GtkWidget *label = gtk_label_new("Enter secret code to allow first admin registration:");
        GtkWidget *entry = gtk_entry_new();
        gtk_entry_set_visibility(GTK_ENTRY(entry), FALSE);
        gtk_box_pack_start(GTK_BOX(content_area), label, FALSE, FALSE, 5);
        gtk_box_pack_start(GTK_BOX(content_area), entry, FALSE, FALSE, 5);

        gtk_widget_show_all(dialog);
        gint response = gtk_dialog_run(GTK_DIALOG(dialog));

        if (response == GTK_RESPONSE_OK) {
            const gchar *text = gtk_entry_get_text(GTK_ENTRY(entry));
            if (g_ascii_strcasecmp(text, "ALLOW ME") == 0) {
                gtk_widget_destroy(dialog);
                admin_count += Registering_Administration(&uni, admin_count);
                return;
            } else {
                GtkWidget *error_dialog = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL,
                                                                 GTK_MESSAGE_ERROR,
                                                                 GTK_BUTTONS_OK,
                                                                 "❌ Incorrect code. Access denied.");
                gtk_dialog_run(GTK_DIALOG(error_dialog));
                gtk_widget_destroy(error_dialog);
            }
        }

        gtk_widget_destroy(dialog);
        return;
    }

    // Block all other cases
    GtkWidget *warn = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_WARNING,
                                             GTK_BUTTONS_OK, "❌ Please login as admin first.");
    gtk_dialog_run(GTK_DIALOG(warn));
    gtk_widget_destroy(warn);
}


static void on_admin_clicked(GtkWidget *widget, gpointer data) {
    int result = Admin_Access(&uni, &student_count, &teacher_count, admin_count);
    if (result == 1) {
        admin_logged_in = 1;
        GtkWidget *dialog = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_INFO,
                                                   GTK_BUTTONS_OK, "✅ Admin login successful!");
        gtk_dialog_run(GTK_DIALOG(dialog));
        gtk_widget_destroy(dialog);
    } else {
        GtkWidget *dialog = gtk_message_dialog_new(NULL, GTK_DIALOG_MODAL, GTK_MESSAGE_ERROR,
                                                   GTK_BUTTONS_OK, "❌ Admin login failed.");
        gtk_dialog_run(GTK_DIALOG(dialog));
        gtk_widget_destroy(dialog);
    }
}

static void on_teacher_clicked(GtkWidget *widget, gpointer data) {
    Teacher_Access(&uni);
}

static void on_student_clicked(GtkWidget *widget, gpointer data) {
    Student_Access(&uni);
}

static void on_update_clicked(GtkWidget *widget, gpointer data) {
    Updating_data(&uni, student_count, teacher_count, admin_count);
}

// -------------------- Main Function -----------------------------

int main(int argc, char *argv[]) {
    gtk_init(&argc, &argv);

    GtkWidget *window, *grid;
    GtkWidget *admin_btn, *teacher_btn, *student_btn, *register_btn, *update_btn;

    window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(window), "University Management");
    gtk_window_set_default_size(GTK_WINDOW(window), 400, 300);
    gtk_container_set_border_width(GTK_CONTAINER(window), 20);
    g_signal_connect(window, "destroy", G_CALLBACK(gtk_main_quit), NULL);

    grid = gtk_grid_new();
    gtk_container_add(GTK_CONTAINER(window), grid);
    gtk_grid_set_row_spacing(GTK_GRID(grid), 10);
    gtk_grid_set_column_spacing(GTK_GRID(grid), 10);

    // Register Admin (only after login)
    register_btn = gtk_button_new_with_label("Register Admin");
    g_signal_connect(register_btn, "clicked", G_CALLBACK(on_register_clicked), NULL);
    gtk_grid_attach(GTK_GRID(grid), register_btn, 0, 0, 1, 1);

    // Admin Login
    admin_btn = gtk_button_new_with_label("Admin Login");
    g_signal_connect(admin_btn, "clicked", G_CALLBACK(on_admin_clicked), NULL);
    gtk_grid_attach(GTK_GRID(grid), admin_btn, 1, 0, 1, 1);

    // Teacher Login
    teacher_btn = gtk_button_new_with_label("Teacher Login");
    g_signal_connect(teacher_btn, "clicked", G_CALLBACK(on_teacher_clicked), NULL);
    gtk_grid_attach(GTK_GRID(grid), teacher_btn, 0, 1, 1, 1);

    // Student Login
    student_btn = gtk_button_new_with_label("Student Login");
    g_signal_connect(student_btn, "clicked", G_CALLBACK(on_student_clicked), NULL);
    gtk_grid_attach(GTK_GRID(grid), student_btn, 1, 1, 1, 1);

    // Update Data
    update_btn = gtk_button_new_with_label("Update Data");
    g_signal_connect(update_btn, "clicked", G_CALLBACK(on_update_clicked), NULL);
    gtk_grid_attach(GTK_GRID(grid), update_btn, 0, 2, 2, 1);

    gtk_widget_show_all(window);
    gtk_main();

    return 0;
}
