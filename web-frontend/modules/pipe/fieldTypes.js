/**
 * Field types for the Pipe application module.
 *
 * Phase 1: CurrencyFieldType and AssigneeSelectFieldType.
 * Remaining field types (CPF, CNPJ, Connector) will be added in Plan 01-03.
 *
 * These are minimal skeleton implementations. Full UI components (field settings
 * forms, filtering, sorting, etc.) will be added in later phases.
 */
import { FieldType } from '@baserow/modules/database/fieldTypes'

import AssigneeSelectFieldCell from '@baserow/modules/pipe/components/fields/AssigneeSelectFieldCell'
import AssigneeSelectRowEditField from '@baserow/modules/pipe/components/fields/AssigneeSelectRowEditField'
import CurrencyFieldCell from '@baserow/modules/pipe/components/fields/CurrencyFieldCell'
import CurrencyRowEditField from '@baserow/modules/pipe/components/fields/CurrencyRowEditField'

// ---------------------------------------------------------------------------
// CurrencyFieldType
// ---------------------------------------------------------------------------

export class CurrencyFieldType extends FieldType {
  static getType() {
    return 'currency'
  }

  static getIconClass() {
    return 'iconoir-dollar'
  }

  getName() {
    return 'Currency'
  }

  getGridViewFieldComponent() {
    return CurrencyFieldCell
  }

  getFunctionalGridViewFieldComponent() {
    return CurrencyFieldCell
  }

  getRowEditFieldComponent() {
    return CurrencyRowEditField
  }

  getCardComponent() {
    return CurrencyFieldCell
  }

  getEmptyValue() {
    return null
  }

  toHumanReadableString(field, value) {
    if (value === null || value === undefined || value === '') return ''
    const currency = field.currency || 'USD'
    const fmt = {
      BRL: { prefix: 'R$\u00a0', thousands: '.', decimal: ',' },
      USD: { prefix: '$', thousands: ',', decimal: '.' },
      EUR: { prefix: '\u20ac', thousands: '.', decimal: ',' },
    }[currency] || { prefix: '$', thousands: ',', decimal: '.' }

    const num = parseFloat(value)
    if (isNaN(num)) return String(value)
    const fixed = Math.abs(num).toFixed(2)
    const [intPart, decPart] = fixed.split('.')
    const formattedInt = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, fmt.thousands)
    return `${num < 0 ? '-' : ''}${fmt.prefix}${formattedInt}${fmt.decimal}${decPart}`
  }
}

// ---------------------------------------------------------------------------
// AssigneeSelectFieldType
// ---------------------------------------------------------------------------

export class AssigneeSelectFieldType extends FieldType {
  static getType() {
    return 'assignee_select'
  }

  static getIconClass() {
    return 'iconoir-user'
  }

  getName() {
    return 'Assignee'
  }

  getGridViewFieldComponent() {
    return AssigneeSelectFieldCell
  }

  getFunctionalGridViewFieldComponent() {
    return AssigneeSelectFieldCell
  }

  getRowEditFieldComponent() {
    return AssigneeSelectRowEditField
  }

  getCardComponent() {
    return AssigneeSelectFieldCell
  }

  getEmptyValue() {
    return null
  }

  toHumanReadableString(field, value) {
    if (value === null || value === undefined) return ''
    return `User #${value}`
  }
}
