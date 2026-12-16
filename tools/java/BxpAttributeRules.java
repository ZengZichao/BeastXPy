/*
 * BxpAttributeRules.java - dump the XML attribute rules of a BEAST jar.
 *
 * Evidence-collection probe used by tools/patch_xml_attributes.py.  It talks
 * to the *official* BEAST jar on the classpath and prints tab-separated
 * records:
 *
 *   ATTR <element> <attribute> <java-type> <REQUIRED|OPTIONAL> <value1|value2|...>
 *
 * The value list is read from dr.xml.StringAttributeRule.validValues (BEAST's
 * own allowed-value list).  It is empty for plain attributes.
 *
 * Only rules declared directly on a parser are reported: an ElementRule
 * describes a *child* element, so its nested rules belong to that child's own
 * parser and are collected from there.  The probe never runs a chain.
 *
 *   javac -encoding UTF-8 -cp ".../lib/beast.jar" -d /tmp/classes BxpAttributeRules.java
 *   java  -cp ".../lib/beast.jar;/tmp/classes" BxpAttributeRules
 *
 * BeastXPy is MIT; BEAST itself is LGPL-2.1.
 */

import dr.app.beast.BeastParser;
import dr.app.beast.BeastVersion;
import dr.util.Version;
import dr.xml.AttributeRule;
import dr.xml.ElementRule;
import dr.xml.StringAttributeRule;
import dr.xml.XMLObjectParser;
import dr.xml.XMLSyntaxRule;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Iterator;
import java.util.List;
import java.util.TreeSet;

public class BxpAttributeRules {

    private static List<String> allowedValues(AttributeRule rule) {
        if (!(rule instanceof StringAttributeRule)) {
            return Collections.emptyList();
        }
        List<String> values = new ArrayList<String>();
        try {
            Field field = StringAttributeRule.class.getDeclaredField("validValues");
            field.setAccessible(true);
            Object raw = field.get(rule);
            if (raw instanceof List) {
                for (Object item : (List<?>) raw) {
                    if (item != null) {
                        values.add(String.valueOf(item));
                    }
                }
            }
        } catch (Throwable ignored) {
            // No reflection access: report the attribute without values.
        }
        return values;
    }

    private static void collect(XMLSyntaxRule rule, String owner, TreeSet<String> lines) {
        if (rule == null) {
            return;
        }
        if (rule instanceof AttributeRule) {
            AttributeRule attribute = (AttributeRule) rule;
            Class<?> type = attribute.getAttributeClass();
            StringBuilder values = new StringBuilder();
            for (String value : allowedValues(attribute)) {
                if (values.length() > 0) {
                    values.append('|');
                }
                values.append(value);
            }
            lines.add("ATTR\t" + owner + "\t" + attribute.getName() + "\t"
                    + (type == null ? "" : type.getName()) + "\t"
                    + (attribute.getOptional() ? "OPTIONAL" : "REQUIRED") + "\t"
                    + values);
        } else if (rule instanceof ElementRule) {
            ElementRule element = (ElementRule) rule;
            XMLSyntaxRule[] nested = element.getRules();
            if (nested != null) {
                for (XMLSyntaxRule child : nested) {
                    collect(child, owner, lines);
                }
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Version version = new BeastVersion();
        BeastParser parser = new BeastParser(
                new String[0], new ArrayList<String>(), false, false, true, version);
        System.out.println("BEAST_VERSION\t" + version.getVersion());

        TreeSet<String> lines = new TreeSet<String>();
        Iterator<?> parsers = parser.getParsers();
        while (parsers.hasNext()) {
            Object object = parsers.next();
            if (!(object instanceof XMLObjectParser)) {
                continue;
            }
            XMLObjectParser xmlParser = (XMLObjectParser) object;
            String[] names = xmlParser.getParserNames();
            if (names == null) {
                continue;
            }
            XMLSyntaxRule[] rules;
            try {
                rules = xmlParser.getSyntaxRules();
            } catch (Throwable ignored) {
                continue;
            }
            if (rules == null) {
                continue;
            }
            for (String name : names) {
                if (name == null || name.length() == 0) {
                    continue;
                }
                for (XMLSyntaxRule rule : rules) {
                    collect(rule, name, lines);
                }
            }
        }
        for (String line : lines) {
            System.out.println(line);
        }
    }
}
