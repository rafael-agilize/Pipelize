/**
 * Field types for the Pipe application module.
 *
 * Phase 1: CurrencyFieldType, AssigneeSelectFieldType, CPFFieldType,
 * CNPJFieldType, and ConnectorFieldType.
 *
 * These are minimal skeleton implementations. Full UI components (field settings
 * forms, filtering, sorting, etc.) will be added in later phases.
 */
import { FieldType } from '@baserow/modules/database/fieldTypes'

import AssigneeSelectFieldCell from '@baserow/modules/pipe/components/fields/AssigneeSelectFieldCell'
import AssigneeSelectRowEditField from '@baserow/modules/pipe/components/fields/AssigneeSelectRowEditField'
import CNPJFieldCell from '@baserow/modules/pipe/components/fields/CNPJFieldCell'
import CNPJRowEditField from '@baserow/modules/pipe/components/fields/CNPJRowEditField'
import CPFFieldCell from '@baserow/modules/pipe/components/fields/CPFFieldCell'
import CPFRowEditField from '@baserow/modules/pipe/components/fields/CPFRowEditField'
import ConnectorFieldCell from '@baserow/modules/pipe/components/fields/ConnectorFieldCell'
import ConnectorRowEditField from '@baserow/modules/pipe/components/fields/ConnectorRowEditField'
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

// ---------------------------------------------------------------------------
// CPFFieldType
// ---------------------------------------------------------------------------

export class CPFFieldType extends FieldType {
  static getType() {
    return 'cpf'
  }

  static getIconClass() {
    return 'iconoir-id-card'
  }

  getName() {
    return 'CPF'
  }

  getGridViewFieldComponent() {
    return CPFFieldCell
  }

  getFunctionalGridViewFieldComponent() {
    return CPFFieldCell
  }

  getRowEditFieldComponent() {
    return CPFRowEditField
  }

  getCardComponent() {
    return CPFFieldCell
  }

  getEmptyValue() {
    return null
  }

  toHumanReadableString(field, value) {
    if (!value) return ''
    const digits = value.replace(/\D/g, '')
    if (digits.length === 11) {
      return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9, 11)}`
    }
    return value
  }
}

// ---------------------------------------------------------------------------
// CNPJFieldType
// ---------------------------------------------------------------------------

export class CNPJFieldType extends FieldType {
  static getType() {
    return 'cnpj'
  }

  static getIconClass() {
    return 'iconoir-building'
  }

  getName() {
    return 'CNPJ'
  }

  getGridViewFieldComponent() {
    return CNPJFieldCell
  }

  getFunctionalGridViewFieldComponent() {
    return CNPJFieldCell
  }

  getRowEditFieldComponent() {
    return CNPJRowEditField
  }

  getCardComponent() {
    return CNPJFieldCell
  }

  getEmptyValue() {
    return null
  }

  toHumanReadableString(field, value) {
    if (!value) return ''
    const digits = value.replace(/\D/g, '')
    if (digits.length === 14) {
      return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8, 12)}-${digits.slice(12, 14)}`
    }
    return value
  }
}

// ---------------------------------------------------------------------------
// ConnectorFieldType
// ---------------------------------------------------------------------------

export class ConnectorFieldType extends FieldType {
  static getType() {
    return 'connector'
  }

  static getIconClass() {
    return 'iconoir-link'
  }

  getName() {
    return 'Connector'
  }

  getGridViewFieldComponent() {
    return ConnectorFieldCell
  }

  getFunctionalGridViewFieldComponent() {
    return ConnectorFieldCell
  }

  getRowEditFieldComponent() {
    return ConnectorRowEditField
  }

  getCardComponent() {
    return ConnectorFieldCell
  }

  getEmptyValue() {
    return []
  }

  toHumanReadableString(field, value) {
    if (!value || value.length === 0) return ''
    return `${value.length} link${value.length === 1 ? '' : 's'}`
  }
}
