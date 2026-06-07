#include <stdio.h>

int main() {
    int n;
    printf("Enter the number of terms: ");
    scanf("%d", &n);

    if (n <= 0) {
        printf("Please enter a positive integer.\n");
        return 1;
    }

    long long a = 0, b = 1;
    printf("Fibonacci Series:\n");

    for (int i = 1; i <= n; i++) {
        printf("%lld", a);
        if (i < n) printf(", ");
        long long next = a + b;
        a = b;
        b = next;
    }
    printf("\n");

    return 0;
}
