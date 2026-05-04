#ifndef C_PROJECT_H
#define C_PROJECT_H

// --- Struct Definitions ---

struct student {
    char name[50];
    int age;
    float gpa;
    int id;
    char address[100];
    char phone[15];
    char email[50];
    char major[50];
    char department[50];
    int year_of_study;
    int semester;
    char Student_username[50];
    char Student_password[50];
};

struct teacher {
    char name[50];
    int age;
    char Position[50];
    int id;
    char email[50];
    char phone[15];
    char address[100];
    char department[50];
    int years_of_experience;
    char qualifications[100];
    char office_location[50];
    char teacher_username[50];
    char teacher_password[50];
};

struct Administration {
    char name[50];
    int age;
    char Position[50];
    int id;
    char email[50];
    char phone[15];
    char address[100];
    char department[50];
    int years_of_experience;
    char qualifications[1000];
    char office_location[50];
    char admin_username[50];
    char admin_password[50];
};

// --- Define university structure ---
struct university {
    struct student students[100];
    struct teacher teachers[100];
    struct Administration admins[10];
};

// --- Function Declarations ---
int Registering_Administration(struct university *uni, int initialization);
int Admin_Access(struct university *uni, int *student_count, int *teacher_count, int admin_count);
void Student_Access(struct university *uni);
void Teacher_Access(struct university *uni);
void Updating_data(struct university *uni, int student_count, int teacher_count, int admin_count);
void Open_data();

#endif // C_PROJECT_H
