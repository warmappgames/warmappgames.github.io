#!/usr/bin/env ruby
# Format reference: IAB ads.txt 1.1, sections 3.2–3.5 (also used by app-ads.txt).

def annotate(level, path, line, message)
  escape = lambda do |value|
    value.to_s.gsub('%', '%25').gsub("\r", '%0D').gsub("\n", '%0A')
  end
  file = escape.call(path).gsub(':', '%3A').gsub(',', '%2C')
  puts "::#{level} file=#{file},line=#{line}::#{escape.call(message)}"
end

def valid_domain?(domain)
  hostname = domain.sub(/\.$/, '')
  labels = hostname.split('.', -1)
  hostname.ascii_only? && hostname.bytesize <= 253 && labels.length >= 2 &&
    !labels.last.match?(/\A[0-9]+\z/) &&
    labels.all? { |label| label.match?(/\A[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\z/i) }
end

def trim_whitespace(value)
  value.gsub(/\A[ \t]+|[ \t]+\z/, '')
end

path = ARGV.fetch(0, 'app-ads.txt')
if ARGV.length > 1
  annotate('error', path, 1, 'Usage: ruby validate-app-ads.rb [app-ads.txt]')
  exit 1
end

begin
  content = File.binread(path).force_encoding(Encoding::UTF_8)
rescue SystemCallError => error
  annotate('error', path, 1, "Cannot read file: #{error.message}")
  exit 1
end
unless content.valid_encoding?
  annotate('error', path, 1, 'File must contain valid UTF-8 text.')
  exit 1
end

content = content.sub(/\A\uFEFF/, '')
records = Hash.new { |hash, key| hash[key] = [] }
errors = 0
record_count = 0
declaration_count = 0

content.split(/\r\n|\n|\r/, -1).each_with_index do |raw_line, index|
  line_number = index + 1
  line = trim_whitespace(raw_line.split('#', 2).first.to_s)
  next if line.empty?

  # Variable values are opaque and may contain commas or spaces.
  if (declaration = line.match(/\A([^\p{Space},=;\p{Cntrl}]+)[ \t]*=(.*)\z/))
    if trim_whitespace(declaration[2]).empty?
      annotate('error', path, line_number, 'Variable declaration requires a value.')
      errors += 1
    else
      declaration_count += 1
    end
    next
  end

  core, extension = line.split(';', 2)
  fields = core.split(',', -1).map { |field| trim_whitespace(field) }
  problems = []
  if fields.length < 3 || fields.length > 4
    problems << "expected 3 or 4 comma-separated fields, found #{fields.length}"
  else
    problems << 'advertising system must be a DNS domain name' unless valid_domain?(fields[0])
    problems << 'seller account ID is required' if fields[1].empty?
    unless %w[DIRECT RESELLER].include?(fields[2].upcase)
      problems << 'relationship must be DIRECT or RESELLER'
    end
    if fields.any? { |field| field.match?(/[\p{Space}\p{Cntrl}]/) }
      problems << 'fields must URL-encode internal whitespace and control characters'
    end
  end
  unless problems.empty?
    annotate('error', path, line_number, "Malformed record: #{problems.join('; ')}.")
    errors += 1
    next
  end

  # An omitted certification ID and an empty optional field have the same meaning.
  fields.pop if fields.length == 4 && fields.last.empty?
  key = [fields, extension && trim_whitespace(extension)]
  records[key] << line_number
  record_count += 1
end

if record_count.zero? && declaration_count.zero? && errors.zero?
  annotate('error', path, 1, 'File contains no seller records or variable declarations.')
  errors += 1
end

duplicate_groups = 0
records.each do |_record, lines|
  next if lines.length == 1

  annotate('error', path, lines.last, "Duplicate record on lines #{lines.join(', ')}.")
  duplicate_groups += 1
end

# Case may be significant to a seller. These groups need human review.
case_groups = records.keys.group_by do |fields, extension|
  [fields.map(&:downcase), extension&.downcase]
end
review_groups = 0
case_groups.each_value do |variants|
  next if variants.length == 1

  lines = variants.flat_map { |variant| records[variant] }.sort
  seller_ids = variants.map { |fields, _extension| fields[1].inspect }.uniq.join(', ')
  annotate('warning', path, lines.first,
           "Capitalization-only record variants on lines #{lines.join(', ')}; " \
           "seller account IDs #{seller_ids}. Review with the advertising system before changing IDs.")
  review_groups += 1
end

puts "Validated #{record_count} seller records and #{declaration_count} variable declarations. " \
     "#{errors} malformed/empty-file errors, #{duplicate_groups} duplicate groups, " \
     "#{review_groups} capitalization-only groups for review."
exit(errors.zero? && duplicate_groups.zero? ? 0 : 1)
