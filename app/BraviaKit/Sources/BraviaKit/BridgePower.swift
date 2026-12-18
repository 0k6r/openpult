import Foundation

/// What powers the bridge, as the app describes it to the user.
///
/// The views turn each case below into one literal string key, so the choice of wording lives here.
public enum BridgePower: Equatable, Sendable {
    /// Replaceable cells (3×AA), firmware 2.0, or a bridge that has not reported yet.
    case batteries
    /// A Li-ion cell charged over USB (Status flags bit5, firmware 2.1+).
    case rechargeable
    /// Runs from USB, e.g. a dongle (flags bit4): no battery to watch.
    case external

    /// The live Status wins; until it arrives, the power source the saved bridge last reported.
    public init(status: BlasterStatus?, saved: SavedBlaster?) {
        if let status {
            self.init(isExternallyPowered: status.isExternallyPowered, isRechargeable: status.isRechargeable)
        } else if let saved {
            self.init(isExternallyPowered: saved.isExternallyPowered, isRechargeable: saved.isRechargeable)
        } else {
            self = .batteries
        }
    }

    init(isExternallyPowered: Bool, isRechargeable: Bool) {
        // External power first: such builds report a fixed 100 % and no voltage.
        if isExternallyPowered {
            self = .external
        } else if isRechargeable {
            self = .rechargeable
        } else {
            self = .batteries
        }
    }

    /// The charge part of the remote's status line, e.g. "Connected · battery 80 %".
    public enum StatusCharge: Equatable, Sendable {
        case batteriesLow
        case batteries(percent: Int)
        case batteryLow
        case battery(percent: Int)
    }

    /// `nil`: the status line shows the connection only (USB power, or no level reported yet).
    public func statusCharge(isLow: Bool, percent: Int?) -> StatusCharge? {
        switch self {
        case .batteries:
            if isLow { return .batteriesLow }
            return percent.map { .batteries(percent: $0) }
        case .rechargeable:
            if isLow { return .batteryLow }
            return percent.map { .battery(percent: $0) }
        case .external:
            return nil
        }
    }

    /// The footer of the bridge sheet when the bridge reports a low battery.
    public enum LowBatteryHint: Equatable, Sendable {
        case replaceBatteries
        case chargeBattery
    }

    public func lowBatteryHint(isLow: Bool) -> LowBatteryHint? {
        guard isLow else { return nil }
        switch self {
        case .batteries: return .replaceBatteries
        case .rechargeable: return .chargeBattery
        case .external: return nil
        }
    }
}
