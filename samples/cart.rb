class Cart < ApplicationRecord
  include Totals, Broadcastable

  belongs_to :account, default: -> { Current.account }
  has_many :line_items, dependent: :destroy

  scope :recent, -> { where(created_at: 1.week.ago..).order(created_at: :desc) }
  enum :status, %w[ open paid shipped ].index_by(&:itself), default: :open

  validates :email, presence: true, format: { with: URI::MailTo::EMAIL_REGEXP }
  after_create_commit -> { broadcast_append_to account }

  rescue_from ActiveRecord::RecordNotFound, with: :gone
  HANDLERS = {
    Stripe::CardError => :declined,
    Net::OpenTimeout => ->(e) { retry_later(e) }
  }

  def add(product, quantity: 1)
    transaction do
      item = line_items.find_or_initialize_by(product: product)
      item.quantity = item.quantity.to_i + quantity
      item.save!
    end
  rescue Stripe::CardError => e
    errors.add(:base, e.message)
  end

  def total
    line_items.map { |item| item.price * item.quantity }.sum
  end

  def ship!
    return if shipped? || line_items.none?
    self.status = :shipped
    names = line_items.collect(&:name).map { |name| name.upcase }
    @notes&.each_with_index { |note, i| puts "#{i}: #{note}" }
    result = if total > 100 then "free" else "paid" end
    case result
    in { shipping: String => kind } then kind
    in [Integer, *] | nil
      puts [1, 2, 3].inject { |a, b| a + b }
    end
    words = title.chars.select { |c| c =~ /[a-z]/ }
    loop { break if words.empty? }
    items.each do |item|
      yield item, self if block_given?
    end
  end
end

CARRIERS = {
  Shipping::Fedex => "FedEx",
  Shipping::Ups => Rate.new(5)
}

Cart.create!(
  account: accounts(:signals),
  email: "david@example.com",
  status: "open"
)
