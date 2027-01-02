// SPDX-License-Identifier: GPL-2.0-only
/*
 * Read the sleep record the APM firmware keeps on Google Tensor (gs101, gs201), read only.
 *
 * The firmware exports named buffers in the APM SRAM; "FLEXPMU_DBG" holds which power states the chip has really entered
 * (MIF, SoC, sleep and SICD counts). Google's kernel finds it through acpm_get_buffer() and shows it in debugfs. This does
 * the same from the APM SRAM that the mainline exynos-acpm driver already maps. Layouts: Google's
 * drivers/soc/google/acpm/fw_header/{common,framework}.h (GPL-2.0).
 *
 * Only 32-bit reads inside the SRAM node from the device tree; every offset the firmware gives is checked against it.
 * Nothing is written. cat /sys/kernel/debug/flexpmu_dbg
 */
#include <linux/debugfs.h>
#include <linux/io.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_address.h>
#include <linux/seq_file.h>

#define INITDATA		0xa000	/* struct acpm_framework, as in exynos-acpm.c */
#define PLUGIN_SIZE		52
#define PLUGIN_OPS		12	/* struct plugin: offset of .plugin_ops */
#define OPS_VERSION_END		60	/* struct plugin_ops: .info.build_version[44..47] */
#define OPS_MAJOR		64	/* .info.major in the low byte */
#define OPS_BUFFERS		68
#define LINE			16

static void __iomem *sram;
static u32 sram_size;
static struct dentry *file;

static bool get(u32 off, u32 *val)
{
	if ((off & 3) || off > sram_size - 4)
		return false;
	*val = readl(sram + off);
	return true;
}

/* struct plugin_buffer: size, address, next, name[12] */
static int find_buffer(const char *want, u32 *addr, u32 *size)
{
	u32 plugins, n, i, ops, end, major, next, name[3];
	int hops = 0;

	if (!get(INITDATA, &plugins) || !get(INITDATA + 4, &n) || n > 64)
		return -EPROTO;
	for (i = 0; i < n; i++) {
		if (!get(plugins + i * PLUGIN_SIZE + PLUGIN_OPS, &ops) || !ops)
			continue;
		/* an old firmware's longer strings leave build_version[47] nonzero: no buffer list there */
		if (!get(ops + OPS_VERSION_END, &end) || end >> 24 || !get(ops + OPS_MAJOR, &major) || !(major & 0xff))
			continue;
		if (!get(ops + OPS_BUFFERS, &next))
			continue;
		for (; next && hops < 256; hops++) {
			u32 this = next;
			char text[13] = {};

			if (!get(this + 12, &name[0]) || !get(this + 16, &name[1]) || !get(this + 20, &name[2]))
				break;
			memcpy(text, name, 12);
			if (!strncmp(text, want, 12))
				return get(this, size) && get(this + 4, addr) ? 0 : -EPROTO;
			if (!get(this + 8, &next))
				break;
		}
	}
	return -ENOENT;
}

static int flexpmu_show(struct seq_file *s, void *unused)
{
	u32 addr, size, off, w[4];
	int err = find_buffer("FLEXPMU_DBG", &addr, &size), i;

	if (err)
		return err;
	if (size > 4096 || addr > sram_size - size)
		return -EPROTO;
	/* each line: an 8-character name and two words */
	for (off = 0; off + LINE <= size; off += LINE) {
		char name[9] = {};

		for (i = 0; i < 4; i++)
			if (!get(addr + off + 4 * i, &w[i]))
				return -EPROTO;
		memcpy(name, w, 8);
		for (i = 0; i < 8; i++)
			if (name[i] && (name[i] < 0x20 || name[i] > 0x7e))
				name[i] = '.';
		seq_printf(s, "%2u %-8s 0x%08x 0x%08x\n", off / LINE, name, w[2], w[3]);
	}
	return 0;
}
DEFINE_SHOW_ATTRIBUTE(flexpmu);

static int __init flexpmu_dbg_init(void)
{
	struct device_node *ipc, *shmem;
	struct resource res;
	int err;

	ipc = of_find_compatible_node(NULL, NULL, "google,gs201-acpm-ipc");
	if (!ipc)
		ipc = of_find_compatible_node(NULL, NULL, "google,gs101-acpm-ipc");
	if (!ipc)
		return -ENODEV;
	shmem = of_parse_phandle(ipc, "shmem", 0);
	of_node_put(ipc);
	if (!shmem)
		return -ENODEV;
	err = of_address_to_resource(shmem, 0, &res);
	of_node_put(shmem);
	if (err)
		return err;
	sram_size = resource_size(&res);
	if (sram_size < INITDATA + 8)
		return -ENODEV;
	sram = ioremap(res.start, sram_size);
	if (!sram)
		return -ENOMEM;
	file = debugfs_create_file("flexpmu_dbg", 0400, NULL, NULL, &flexpmu_fops);
	return 0;
}

static void __exit flexpmu_dbg_exit(void)
{
	debugfs_remove(file);
	iounmap(sram);
}

module_init(flexpmu_dbg_init);
module_exit(flexpmu_dbg_exit);
MODULE_DESCRIPTION("Google Tensor APM firmware sleep record, read only");
MODULE_LICENSE("GPL");
