# frozen_string_literal: true
require "bundler/setup"
require_relative "../config/environment"
source "https://rubygems.org"
gem "rails", "~> 8.0"
gem "propshaft", github: "rails/propshaft", branch: "main"
Rails.application.routes.draw do
  resources :boards, only: %i[ index show ], param: :slug
  get "up" => "rails/health#show", as: :rails_health_check
  root to: "boards#index"
  match "/search" => "searches#show", via: [ :get, :post ]
  mount ActionCable.server => "/cable"
  constraints(->(req) { req.format == :json }) { resources :cards }
end
class CreateCards < ActiveRecord::Migration[8.0]
  def change
    create_table :cards, id: :uuid do |t|
      t.references :board, null: false, foreign_key: true
      t.string :title, null: false, default: ""
      t.index [ :board_id, :title ], unique: true, where: "title is not null"
    end
  end
end
module Card::Closeable
  extend ActiveSupport::Concern
  included do
    has_one :closure, dependent: :destroy
    scope :closed, -> { joins(:closure) }
    scope :by, ->(user) { where(closures: { user: user }) if user }
    delegate :name, to: :board, prefix: true, allow_nil: true
  end
  class_methods do
    def close_all(...) = find_each { |card| card.close(...) }
  end
  def closed? = closure.present?
  def close(user: Current.user, **options, &block)
    unless closed?
      transaction { create_closure!(user: user); track_event(:closed, **options) }
      block&.call(self) || true
    end
  end
  def self.config = @config ||= Config.new(**defaults)
  private
    attr_reader :io, :mutex
    def host = ENV.fetch("HOST") { "localhost" }
end
Point = Struct.new(:x, :y) do
  def +(other) = Point.new(x + other.x, y + other.y)
  def <=>(other) = [x, y] <=> [other.x, other.y]
  def [](i) = i == 0 ? x : y
  def !; false; end
end
Money = Data.define(:amount, :currency)
RATES = { 1 => 0.5, 2 => 0.75 }.freeze
MIME = {
  "text/html" => :html,
  :json => "application/json",
  nil => :none,
  Integer => ->(v) { v.to_s },
  Foo::Bar => Baz::Qux,
  Foo::Bar => Baz::Qux.new(self),
  Card::Closeable => {
    size: 1
  }
}
$stdout.sync = true
$stderr.puts "usage: #{$0} [options]" if ARGV.empty?
$: << File.expand_path("../lib", __dir__)
$redis ||= Redis.new(url: ENV["REDIS_URL"])
puts "Hello, #{name}!" unless name.nil?
puts `git rev-parse HEAD`.strip
x = a ? b : c
y = values.sum { _1 * 2 } + it.size
z = list.map(&:to_s).zip(other.map(&method(:Integer)))
total += line.price * line.quantity
a, (b, *c), d = 1, [2, 3, 4], 5
hash => { user: { name:, email: } }
if user in { role: "admin" | "owner", age: 18.. }
case [status, body]
in [200..299, { id: Integer => id }] then id
in [404 | 410, _] then nil
in Point(x:, y:) if x == y then :diagonal
in Foo::Bar | Foo::Baz => thing
in ^expected
else raise ArgumentError, "no match: #{body.inspect}"
end
case value
when Foo::Bar, Foo::Baz then :foo
when /\A\d+\z/ then value.to_i
when ->(n) { n > 5 } then :big
end
begin
  Timeout.timeout(5) { socket.read_nonblock(1024) }
rescue Errno::ECONNRESET, IO::WaitReadable => error
  retry if (tries += 1) < 3
rescue Net::ReadTimeout
  raise
ensure
  socket&.close
end
until queue.empty? do process(queue.pop) end
while line = gets do puts line end
for i in 0..10 do puts i end
for card in cards
loop do
  break unless running?
end
loop {
  tick
}
5.times { |i| print i, " " }
1.upto(3) { |i; tmp| tmp = i }
items.each_slice(2) { |a, b| puts a, b }
items.inject { |memo, (key, value)| memo.merge(key => value) }
items.each { |item| item.update!(done: true) }
handler = lambda { |event| event.call }
handler = proc do |event, *rest|
define_method(:"#{name}?") { !!public_send(name) }
instance_variable_set(:"@#{name}", value)
text = <<~SQL.squish
sql = "SELECT * FROM cards WHERE id = #{id};"
words = %w[let match fn struct impl use]
let(:user) { users(:david) }
let(:board) do
let!(:card) { create(:card) }
let :mode do
expect(card).to be_closed
expect { card.close }.to change(Closure, :count).by(1)
it "closes" do
describe Card::Closeable, type: :model do
assert_equal "Closed", card.reload.status
assert_difference -> { Card.count }, 1 do
assert card.closed?, "should be closed"
allow(Rails).to receive(:env).and_return("test".inquiry)
render json: card, status: :created and return
redirect_to @card, notice: "Saved!", status: :see_other
respond_to { |format| format.turbo_stream; format.html }
broadcasts_to ->(card) { [ card.board, :cards ] }
format("%05.2f", price)
warn "deprecated!"
File.open("x", "w") { |f| f.write(data) }
self.class.name.demodulize.underscore
self.title = title.strip
self[:title] ||= "Untitled"
use Rack::Runtime
use Rack::Static, urls: ["/assets"], root: "public"
run Rails.application
include Foo::Bar
extend Forwardable
alias_method :old, :new
undef_method :old
return self unless block
yield(self, *args)
name: self.name,
user: Current.user,
Net::HTTP.start(uri.host, uri.port, use_ssl: true) do |http|
Net::HTTP::Get.new(uri)
Foo::Bar::BAZ.fetch(:a)
OpenSSL::Digest::SHA256.hexdigest(data)
Process::clock_gettime(Process::CLOCK_MONOTONIC)
::Rails.logger.info { "done in #{elapsed}ms" }
Rational(3, 4) + 2r + 3i
"a".ord..122
[1, 2, 3].each_cons(2).to_a
puts [*1..3, *"a".."c"].inspect
{ a: 1, **other }
%i[ a b ].each { |m| define_method(m) { } }
#[1] see the note
#!/usr/bin/env ruby
=begin
=end
__END__
link_to(
let(:card) {
  Foo::Bar,
  Foo::Bar::BAZ
assert_equal(
  size,
arr[..3] + arr[1..]
validates_with(Foo::Bar, on: :create)
if card.matches?({
  self,
x = if y then 1 else 2 end
result = begin
title&.then { |t| puts(t) }
p(*args, **opts, &block)
foo.each_pair { |k, v| h[k] = v || {} }
# Is this right (maybe)?
raise "stuck" if (match = line.match(/x/)).nil?
puts "done (really)?"
