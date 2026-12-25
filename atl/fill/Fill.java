import java.io.*;
import java.util.*;
import java.util.zip.*;
import javax.xml.parsers.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import org.w3c.dom.*;

/**
 * Fills the gaps in ATL's Android classes with placeholders.
 *   Fill atl-classes.jar android.jar api-versions.xml API out.jar
 * Every public class, method and field that Android version API has and ATL lacks is added. A placeholder method logs
 * "ATL-FILL class.method" the first time it is called and returns null, 0 or false ("this" for builder-style methods).
 * Generated AppOps checks and permission queries explicitly deny unsupported operations.
 * Nothing that ATL implements is changed. The output holds parts of the SDK: local use only, don't publish it.
 */
public class Fill {
	static final Map<String, ClassNode> atl = new TreeMap<>(), sdk = new HashMap<>();
	static final Map<String, Element> versions = new HashMap<>();
	static final Map<String, Map<String, Integer>> members = new HashMap<>();
	static int api;

	static Map<String, ClassNode> read(String jar) throws IOException {
		Map<String, ClassNode> out = new HashMap<>();
		try (ZipFile z = new ZipFile(jar)) {
			for (ZipEntry e : Collections.list(z.entries())) {
				if (!e.getName().endsWith(".class")) continue;
				ClassNode n = new ClassNode();
				new ClassReader(z.getInputStream(e).readAllBytes()).accept(n, 0);
				out.put(n.name, n);
			}
		}
		return out;
	}

	static int since(Element e, int inherited) {
		String s = e.getAttribute("since");
		return s.isEmpty() ? inherited : Integer.parseInt(s.split("\\.")[0]);
	}

	static boolean inApi(String cls, String member) {
		Element e = versions.get(cls);
		if (e == null || since(e, 1) > api) return false;
		if (member == null) return true;
		Integer v = members.get(cls).get(member);
		return v == null || v <= api; // unlisted: declared on a parent there, harmless to add
	}

	/** Does ATL's version of the class have this member, itself or from a parent? */
	static boolean has(String cls, String name, String desc, boolean method) {
		if (cls == null) return false;
		ClassNode c = atl.containsKey(cls) ? atl.get(cls) : sdk.get(cls);
		if (c == null) return false;
		if (method) { for (MethodNode m : c.methods) if (m.name.equals(name) && m.desc.equals(desc)) return true; }
		else for (FieldNode f : c.fields) if (f.name.equals(name) && f.desc.equals(desc)) return true;
		if (name.equals("<init>")) return false;
		if (has(c.superName, name, desc, method)) return true;
		for (String i : c.interfaces) if (has(i, name, desc, method)) return true;
		return false;
	}

	static final Set<MethodNode> added = new HashSet<>();
	static final Map<String, String> EMPTY = Map.of("Ljava/util/List;", "emptyList", "Ljava/util/Collection;", "emptyList", "Ljava/util/Set;", "emptySet", "Ljava/util/Map;", "emptyMap");

	static boolean prefix(String shorter, String longer) {
		Type[] s = Type.getArgumentTypes(shorter), l = Type.getArgumentTypes(longer);
		return s.length <= l.length && Arrays.equals(s, Arrays.copyOf(l, s.length));
	}

	/** The parent's constructor that takes the most of these arguments, in this order; null when none takes any. */
	static String parentConstructor(String parent, String desc) {
		ClassNode c = atl.containsKey(parent) ? atl.get(parent) : sdk.get(parent);
		String best = null;
		if (c != null)
			for (MethodNode o : c.methods)
				if (o.name.equals("<init>") && (o.access & (Opcodes.ACC_PUBLIC | Opcodes.ACC_PROTECTED)) != 0 && !o.desc.equals("()V") && prefix(o.desc, desc)
						&& (atl.containsKey(parent) || inApi(parent, o.name + o.desc)) && (best == null || o.desc.length() > best.length())) best = o.desc;
		return best;
	}

	/** False when no sound placeholder is possible. */
	static boolean placeholder(ClassNode owner, MethodNode m, boolean dropAbstract) {
		if ((m.access & Opcodes.ACC_ABSTRACT) != 0) {
			if (!dropAbstract) return true;
			m.access &= ~Opcodes.ACC_ABSTRACT;
		} else if (m.name.equals("<clinit>")) {
			return true;
		}
		m.access &= ~(Opcodes.ACC_FINAL | Opcodes.ACC_NATIVE);
		InsnList code = new InsnList();
		if (m.name.equals("<init>") && dropAbstract) { // a class of ATL's own: start from one of its constructors
			MethodNode best = null;
			for (MethodNode o : owner.methods)
				if (o.name.equals("<init>") && !added.contains(o) && prefix(o.desc, m.desc) && (best == null || o.desc.length() > best.desc.length())) best = o;
			String target = owner.name, desc = best == null ? null : best.desc;
			if (best == null && !owner.methods.stream().anyMatch(o -> o.name.equals("<init>") && !added.contains(o)) || best == null && has(owner.superName, "<init>", "()V", true)) {
				target = owner.superName;
				desc = "()V";
			}
			if (desc == null || !has(target, "<init>", desc, true)) return false;
			code.add(new VarInsnNode(Opcodes.ALOAD, 0));
			int slot = 1;
			for (Type t : Type.getArgumentTypes(desc)) {
				code.add(new VarInsnNode(t.getOpcode(Opcodes.ILOAD), slot));
				slot += t.getSize();
			}
			code.add(new MethodInsnNode(Opcodes.INVOKESPECIAL, target, "<init>", desc, false));
		} else if (m.name.equals("<init>") && parentConstructor(owner.superName, m.desc) != null) { // a new class: hand the arguments on, such as the context of a view
			String desc = parentConstructor(owner.superName, m.desc);
			code.add(new VarInsnNode(Opcodes.ALOAD, 0));
			int slot = 1;
			for (Type t : Type.getArgumentTypes(desc)) {
				code.add(new VarInsnNode(t.getOpcode(Opcodes.ILOAD), slot));
				slot += t.getSize();
			}
			code.add(new MethodInsnNode(Opcodes.INVOKESPECIAL, owner.superName, "<init>", desc, false));
		} else if (m.name.equals("<init>")) // or keep the call the SDK has, with nulls
			for (AbstractInsnNode i : m.instructions.toArray()) {
				if (i.getOpcode() == Opcodes.NEW && ((TypeInsnNode)i).desc.equals("java/lang/RuntimeException")) break;
				if (i.getOpcode() >= 0) { m.instructions.remove(i); code.add(i); }
			}
		code.add(new LdcInsnNode(owner.name.replace('/', '.') + "." + m.name + m.desc));
		code.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "android/atl/ATLFill", "hit", "(Ljava/lang/String;)V", false));
		Type r = Type.getReturnType(m.desc);
		boolean self = (m.access & Opcodes.ACC_STATIC) == 0 && r.getSort() == Type.OBJECT && r.getInternalName().equals(owner.name);
		// Generic zero is a grant for both Android permission APIs. Read the
		// denial constants from this SDK and fail the build if either is absent.
		if (r == Type.INT_TYPE && owner.name.equals("android/app/AppOpsManager")
				&& m.name.matches("(unsafeCheck|check|note|start)(Proxy)?Op(Raw)?(NoThrow)?")) {
			code.add(new LdcInsnNode(sdkConstant(owner.name, "MODE_ERRORED")));
		} else if (r == Type.INT_TYPE && owner.name.startsWith("android/content/")
				&& m.name.startsWith("check") && m.name.endsWith("Permission")) {
			code.add(new LdcInsnNode(sdkConstant("android/content/pm/PackageManager", "PERMISSION_DENIED")));
		} else if (self) code.add(new VarInsnNode(Opcodes.ALOAD, 0));
		// Android gives an empty list where there is nothing, and apps walk through it without a check
		else if (EMPTY.containsKey(r.getDescriptor())) code.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "java/util/Collections", EMPTY.get(r.getDescriptor()), "()" + (r.getInternalName().equals("java/util/Collection") ? "Ljava/util/List;" : r.getDescriptor()), false));
		else if (r.getSort() == Type.OBJECT || r.getSort() == Type.ARRAY) code.add(new InsnNode(Opcodes.ACONST_NULL));
		else if (r == Type.LONG_TYPE) code.add(new InsnNode(Opcodes.LCONST_0));
		else if (r == Type.FLOAT_TYPE) code.add(new InsnNode(Opcodes.FCONST_0));
		else if (r == Type.DOUBLE_TYPE) code.add(new InsnNode(Opcodes.DCONST_0));
		else if (r != Type.VOID_TYPE) code.add(new InsnNode(Opcodes.ICONST_0));
		code.add(new InsnNode(r.getOpcode(Opcodes.IRETURN)));
		m.instructions = code;
		m.tryCatchBlocks = new ArrayList<>();
		m.localVariables = null;
		return true;
	}

	private static int sdkConstant(String owner, String name) {
		for (FieldNode field : sdk.get(owner).fields)
			if (field.name.equals(name) && field.value instanceof Integer value)
				return value;
		throw new IllegalStateException("Missing SDK constant " + owner + "." + name);
	}

	public static void main(String[] a) throws Exception {
		atl.putAll(read(a[0]));
		sdk.putAll(read(a[1]));
		api = Integer.parseInt(a[3]);
		NodeList l = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(new File(a[2])).getElementsByTagName("class");
		for (int i = 0; i < l.getLength(); i++) {
			Element c = (Element)l.item(i);
			versions.put(c.getAttribute("name"), c);
			Map<String, Integer> m = new HashMap<>();
			for (Node n = c.getFirstChild(); n != null; n = n.getNextSibling())
				if (n instanceof Element e && (e.getTagName().equals("method") || e.getTagName().equals("field")))
					m.put(e.getAttribute("name"), since(e, since(c, 1)));
			members.put(c.getAttribute("name"), m);
		}
		int classes = 0, methods = 0, fields = 0;
		List<ClassNode> fresh = new ArrayList<>();
		for (ClassNode s : sdk.values()) {
			if (!s.name.startsWith("android/") || !inApi(s.name, null)) continue;
			ClassNode c = atl.get(s.name);
			if (c == null) {
				s.methods.removeIf(m -> !inApi(s.name, m.name + m.desc)); // apps built for newer versions would override them with classes we lack
				for (MethodNode m : s.methods) placeholder(s, m, false);
				fresh.add(s);
				classes++;
				continue;
			}
			if ((c.access & (Opcodes.ACC_ENUM | Opcodes.ACC_ANNOTATION)) != 0) continue;
			List<MethodNode> newMethods = new ArrayList<>();
			for (MethodNode m : s.methods)
				if (!m.name.equals("<clinit>") && inApi(s.name, m.name + m.desc) && !has(c.name, m.name, m.desc, true)) newMethods.add(m);
			for (FieldNode f : s.fields)
				if (inApi(s.name, f.name) && !has(c.name, f.name, f.desc, false)) {
					if ((c.access & Opcodes.ACC_INTERFACE) == 0) f.access &= ~Opcodes.ACC_FINAL;
					c.fields.add(f);
					fields++;
				}
			for (MethodNode m : newMethods) {
				if (!placeholder(c, m, true)) continue;
				added.add(m);
				c.methods.add(m);
				methods++;
			}
			c.version = Math.max(c.version & 0xffff, Opcodes.V1_8);
		}
		for (ClassNode s : fresh) atl.put(s.name, s);
		try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(a[4]))) {
			z.setLevel(1);
			for (ClassNode c : atl.values()) {
				ClassWriter w = new ClassWriter(ClassWriter.COMPUTE_MAXS);
				c.accept(w);
				z.putNextEntry(new ZipEntry(c.name + ".class"));
				z.write(w.toByteArray());
				z.closeEntry();
			}
		}
		System.out.println("placeholders: " + classes + " classes, " + methods + " methods, " + fields + " fields");
	}
}
