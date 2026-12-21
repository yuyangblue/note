#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void print_values(const unsigned *a, size_t n)
{
    for (size_t i = 0; i < n; ++i)
        printf(" %3u", a[i]);
    putchar('\n');
}

static void counting_pass(unsigned *a, size_t n, unsigned exp,
                          unsigned *out, bool verbose)
{
    size_t count[10] = {0};
    for (size_t i = 0; i < n; ++i)
        ++count[a[i] / exp % 10];
    if (verbose) {
        printf("Digit place %u | counts:", exp);
        for (int d = 0; d < 10; ++d)
            printf(" %zu", count[d]);
        putchar('\n');
    }
    for (int d = 1; d < 10; ++d)
        count[d] += count[d - 1];
    if (verbose) {
        printf("Prefix sums:");
        for (int d = 0; d < 10; ++d)
            printf(" %zu", count[d]);
        putchar('\n');
    }
    for (size_t i = n; i > 0; --i) {
        unsigned value = a[i - 1];
        unsigned digit = value / exp % 10;
        out[--count[digit]] = value;
    }
    memcpy(a, out, n * sizeof *a);
}

static bool radix_sort(unsigned *a, size_t n, bool verbose)
{
    if (n == 0)
        return true;
    unsigned max = a[0];
    for (size_t i = 1; i < n; ++i)
        if (a[i] > max)
            max = a[i];
    unsigned *out = calloc(n, sizeof *out);
    if (!out)
        return false;
    for (unsigned exp = 1; ; exp *= 10) {
        counting_pass(a, n, exp, out, verbose);
        if (verbose) {
            printf("After pass: ");
            print_values(a, n);
        }
        if (max / exp < 10)
            break;
    }
    free(out);
    return true;
}

static void bubble_sort(unsigned *a, size_t n)
{
    for (size_t end = n; end > 1; --end) {
        bool changed = false;
        for (size_t i = 1; i < end; ++i) {
            if (a[i - 1] > a[i]) {
                unsigned temp = a[i];
                a[i] = a[i - 1];
                a[i - 1] = temp;
                changed = true;
            }
        }
        if (!changed)
            break;
    }
}

static bool bucket_sort(unsigned *a, size_t n, bool verbose)
{
    if (n == 0)
        return true;
    unsigned min = a[0], max = a[0];
    for (size_t i = 1; i < n; ++i) {
        if (a[i] < min)
            min = a[i];
        if (a[i] > max)
            max = a[i];
    }
    size_t width = (max - min) / n + 1;
    size_t *start = calloc(n + 1, sizeof *start);
    size_t *cursor = calloc(n, sizeof *cursor);
    unsigned *data = calloc(n, sizeof *data);
    if (!start || !cursor || !data) {
        free(start);
        free(cursor);
        free(data);
        return false;
    }
    for (size_t i = 0; i < n; ++i)
        ++start[(a[i] - min) / width + 1];
    for (size_t b = 0; b < n; ++b)
        start[b + 1] += start[b];
    memcpy(cursor, start, n * sizeof *cursor);
    for (size_t i = 0; i < n; ++i) {
        size_t b = (a[i] - min) / width;
        data[cursor[b]++] = a[i];
    }
    for (size_t b = 0; b < n; ++b) {
        unsigned *items = data + start[b];
        size_t size = start[b + 1] - start[b];
        if (verbose) {
            printf("B%zu [%3zu,%3zu]  ", b, min + b * width, min + (b + 1) * width - 1);
            if (!size)
                puts("(empty)");
            for (size_t i = 0; i < size; ++i)
                printf(" %3u", items[i]);
        }
        bubble_sort(items, size);
        if (verbose && size) {
            printf("  -> ");
            print_values(items, size);
        }
    }
    memcpy(a, data, n * sizeof *a);
    free(data);
    free(cursor);
    free(start);
    return true;
}

static int compare(const void *left, const void *right)
{
    unsigned a = *(const unsigned *)left, b = *(const unsigned *)right;
    return (a > b) - (a < b);
}

int main(int argc, char **argv)
{
    unsigned a[] = {329, 457, 657, 839, 436, 720, 355, 329, 0, 999};
    size_t n = sizeof a / sizeof a[0];
    unsigned expected[sizeof a / sizeof a[0]];
    if (argc != 2 || (strcmp(argv[1], "radix") && strcmp(argv[1], "bucket"))) {
        fprintf(stderr, "Usage: %s radix | bucket\n", argv[0]);
        return EXIT_FAILURE;
    }
    memcpy(expected, a, sizeof a);
    qsort(expected, n, sizeof *expected, compare);
    printf("Input:      ");
    print_values(a, n);
    bool ok = strcmp(argv[1], "radix") == 0
              ? radix_sort(a, n, true) : bucket_sort(a, n, true);
    if (!ok) {
        fputs("Allocation failed\n", stderr);
        return EXIT_FAILURE;
    }
    printf("Sorted:     ");
    print_values(a, n);
    if (memcmp(a, expected, sizeof a) != 0) {
        fputs("Check failed\n", stderr);
        return EXIT_FAILURE;
    }
    puts("Check against qsort: PASS");
    return EXIT_SUCCESS;
}
