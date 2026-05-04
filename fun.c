#include <stdio.h>
void fun(){
    printf("Hello, World!\n");
}

int *fun1(int *a,int *b){
    printf("Hello, Universe! %d\n", *a);
    return (int *)((*a) + (*b));
}
int main(){
fun();
int x = 5, y = 10;
printf("Sum: %d\n", fun1(&x, &y));

    return 0;
}