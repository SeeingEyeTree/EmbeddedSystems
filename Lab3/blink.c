#define _FILE_OFFSET_BITS 64 // physical address is above 4 GB; needs 64-bit off_t
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>

#define AON_GPIO_PHYS  0x107d517c00ULL // AON GPIO bank 0

// brcmstb GPIO bank 0 register offsets
#define GIO_DATA 0x04 // pin levels / output values
#define GIO_IODIR 0x08 // 1 = input, 0 = output

#define PIN 9 // AON GPIO 9, ACT LED

#define DOT 200000
#define DASH (3 * 200000)
#define SYMBOL_GAP 200000
#define LETTER_GAP (3 * 200000 - SYMBOL_GAP)  // blink() already adds one symbol gap

static volatile uint32_t *data;

static void blink(useconds_t on_time) {
    *data &= ~(1u << PIN); // On invers it to turn on
    usleep(on_time);
    *data |= (1u << PIN); // Off
    usleep(SYMBOL_GAP);
}

int main(void) {
    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("open /dev/mem (need sudo)"); return 1; }

    uint64_t psz  = (uint64_t)sysconf(_SC_PAGESIZE); // 16 KB on Pi 5 it did not work with out this
    uint64_t page = AON_GPIO_PHYS & ~(psz - 1);
    uint64_t off  = AON_GPIO_PHYS - page;
    volatile uint8_t *map = mmap(NULL, psz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)page);
    if (map == MAP_FAILED) { 
        perror("mmap"); return 1; 
    }

    volatile uint32_t *iodir = (volatile uint32_t *)(map + off + GIO_IODIR);
    data = (volatile uint32_t *)(map + off + GIO_DATA);

    //printf("IODIR=%08x DATA=%08x\n", *iodir, *data);  // sanity check
    *data |= (1u << PIN); // start with LED off
    *iodir &= ~(1u << PIN); // pin 9 -> output

    while (true) {
        for (int i = 0; i < 3; i++) blink(DOT); // s
        usleep(LETTER_GAP);
        for (int i = 0; i < 3; i++) blink(DASH); // o
        usleep(LETTER_GAP);
        for (int i = 0; i < 3; i++) blink(DOT); // s
        usleep(4 * UNIT);
    }
}
